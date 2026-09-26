\"\"\"Telegram bot handler for image generation via ComfyUI.\"\"\"

import asyncio
import json
import uuid
import logging

import httpx
from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

COMFYUI_SERVER = "http://127.0.0.1:8188"

DEFAULT_WORKFLOW = {
    "1": {"inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"}, "class_type": "CheckpointLoaderSimple"},
    "2": {"inputs": {"text": "", "clip": ["1", 1]}, "class_type": "CLIPTextEncode"},
    "3": {"inputs": {"width": 512, "height": 512, "batch_size": 1}, "class_type": "EmptyLatentImage"},
    "4": {"inputs": {"seed": 42, "steps": 4, "cfg": 1.5, "sampler_name": "euler", "scheduler": "normal", "denoise": 1.0,
                     "model": [1, 0], "positive": [2, 0], "negative": [2, 0], "latent_image": [3, 0]},
     "class_type": "KSampler"},
    "5": {"inputs": {"samples": [4, 0], "vae": [1, 2]}, "class_type": "VAEDecode"},
    "6": {"inputs": {"filename_prefix": "telegram_draw", "images": [5, 0]}, "class_type": "SaveImage"}
}

def _make_workflow(prompt: str, seed: int | None = None, steps: int = 4, cfg: float = 1.5, width: int = 512, height: int = 512) -> dict:
    import copy
    workflow = copy.deepcopy(DEFAULT_WORKFLOW)
    workflow["2"]["inputs"]["text"] = prompt
    workflow["3"]["inputs"]["width"] = width
    workflow["3"]["inputs"]["height"] = height
    workflow["4"]["inputs"]["seed"] = seed if seed is not None else 42
    workflow["4"]["inputs"]["steps"] = steps
    workflow["4"]["inputs"]["cfg"] = cfg
    return workflow

async def _queue_prompt(workflow: dict, client_id: str) -> str:
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{COMFYUI_SERVER}/prompt", json={"prompt": workflow, "client_id": client_id}, timeout=30.0)
        resp.raise_for_status()
        result = resp.json()
        prompt_id = result.get("prompt_id")
        if not prompt_id:
            raise RuntimeError("No prompt_id in ComfyUI response")
        return prompt_id

async def _get_history(prompt_id: str) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{COMFYUI_SERVER}/history/{prompt_id}", timeout=30.0)
        resp.raise_for_status()
        return resp.json()

async def _get_image(filename: str, subfolder: str, folder_type: str) -> bytes:
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{COMFYUI_SERVER}/view", params={"filename": filename, "subfolder": subfolder, "type": folder_type}, timeout=30.0)
        resp.raise_for_status()
        return resp.content

async def draw_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = update.message.text or ""
    parts = text.split(None, 1)
    if len(parts) < 2:
        await update.message.reply_text("Usage: /draw <prompt>")
        return
    prompt = parts[1].strip()
    if not prompt:
        await update.message.reply_text("Prompt cannot be empty.")
        return
    await update.message.reply_text("Generating image…")
    client_id = str(uuid.uuid4())
    workflow = _make_workflow(prompt)
    try:
        prompt_id = await _queue_prompt(workflow, client_id)
        for _ in range(30):  # up to 30 seconds
            hist = await _get_history(prompt_id)
            if prompt_id in hist and hist[prompt_id].get("outputs"):
                for node_id, out in hist[prompt_id]["outputs"].items():
                    if "images" in out:
                        for img in out["images"]:
                            image_data = await _get_image(img["filename"], img["subfolder"], img["type"])
                            await update.message.reply_photo(photo=image_data)
                            return
                await update.message.reply_text("No image found in output.")
                return
            elif prompt_id in hist and hist[prompt_id].get("status", {}).get("status_str") == "error":
                await update.message.reply_text(f"Generation error: {hist[prompt_id]['status']}")
                return
            await asyncio.sleep(1)
        await update.message.reply_text("Timeout waiting for generation.")
    except Exception as e:
        logger.exception("Error in draw_cmd")
        await update.message.reply_text(f"Error: {e}")