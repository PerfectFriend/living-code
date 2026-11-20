---
name: paranoid-platform-architecture
description: Use when building the Paranoid/NeXXus storage swarm.
---

# Paranoid / NeXXus platform architecture

Источники истины (проверено 2026-11-16):
- `~/Projects/NeXXus-Node/NEXXUS_SPECIFICATION_V2.md` — storage swarm: секции 16 ГБ, бартер 16→2 ГБ, квота `2 + (N-1)*2` ГБ, Zero-Empty Payout (`Income = ForeignGB × 1.25 NEXX/день`), xFTP-чанк 16384 B, RF=6 hot / RF=4 cold, Merkle на BLAKE3, PoR-челлендж каждые 6 ч, slashing >24ч/>14д/>28д, Panic Duress PIN + decoy.
- `~/Projects/ParanoidX-Node/docs/` — ISLAND.md (остров, TLR/серебро, RWA), WHITE-PAPER-RU, FRANCHISE-SILVER-STANDARD.md, A0-release-notes (Vault 2 ГБ, onion-релеи).
- `~/Projects/simplex-rs` (GitHub PerfectFriend/RustSimplex) — Rust-ядро протоколов, live-interop с smp11:5223/xftp1.

Стратегическое решение владельца (2026-11-16): **серебро/токен убрать из ядра**. Ценность = «доказанное хранение» (PoR + Merkle + time-lock) на сети доверенных ёмкостей; монетизация позже (подписки нод, аренда места, комиссия marketplace, enterprise). Токен, если будет — расчётная единица внутри существующей экономики.

Экономика узла (расчёт): sunk-cost телефон 100 ГБ → себестоимость ~$0.006/ГБ·мес (электричество) vs S3 $0.023 → маржа ~75%; при покупке устройства за $300 — убыток, поэтому модель держится на «телефон уже есть».

План слоёв:
1. `shard.rs`: RS-erasure (6,4) — 4 data + 2 parity, любые 4 восстанавливают; overhead 1.5x; для мобильных лучше (8,5).
2. panic-wipe: duress-PIN → wipe_local + announce LEAVE + decoy-профиль; паника НЕ уничтожает данные в облаке (RS-репликация их спасёт).
3. Внешний диск = ещё одна 16-ГБ секция.
4. Аренда ёмкости: E2E-шарды, PoR, рейтинг (uptime/ping/место), анти-эклипс (разные ASN), биллинг за занятые GB·часы.
5. Платежи (если понадобится): non-custodial, USDT (TRC-20/ERC-20) + BTC + USDC, цены в фиате/пересчёт по курсу, marketplace-платежи выключены до лицензии (иначе money transmission).

Юрисдикция (по VARA/CBUAE rulebooks, 2026): UAE-путь = DMCC commercial licence + VARA (ATI → VASP Licence, 8–12 мес, approved persons, capital); платёжный токен/AED — CBUAE (SVF / Payment Token, 15 млн AED + 0.5–2%); US GENIUS Act — только payment stablecoins с фиат-резервами, серебро не подходит, дивиденды-как-акции = Howey-риск. Микронация не даёт юрисдикции: NFT-паспорт = identity/community credential, не travel document.

Контент магазина приложений (готовые заготовки): CyberTarot1 (локально, уже `crates/`), PerfectFriend/NailiX-Android (маникюр), WEED-GURU-TAROT, CyberTarot-Remix, MadGammon (MTG-подобное), VGCats/CatVanGogh (кошки). Медицинский дневник — отсутствует, новая работа.

Ограничение по линии поведения: помогать с privacy/censorship-resistant tech (SMP/onion, E2E, self-hosted); не помогать с обходом AML/KYC или сокрытием незаконных финансовых потоков.
