#!/usr/bin/env python3
"""
convert-percentages-to-pixels.py

Helper script to convert vision model percentage outputs to pixel coordinates
given image dimensions.

Usage:
    python convert-percentages-to-pixels.py --width 1280 --height 720 --percentages 8,22,18,28
    or
    echo "8,22,18,28" | python convert-percentages-to-pixels.py --width 1280 --height 720
"""

import argparse
import sys

def convert_percent_to_pixels(width, height, percentages):
    """
    Convert a list of four percentages [x_min_p, y_min_p, x_max_p, y_max_p] to pixel coordinates.
    
    Args:
        width (int): Image width in pixels
        height (int): Image height in pixels
        percentages (list): List of four numbers [x_min_p, y_min_p, x_max_p, y_max_p] in percentages
    
    Returns:
        tuple: (x1, y1, x2, y2) pixel coordinates
    """
    if len(percentages) != 4:
        raise ValueError("Percentages list must contain exactly four numbers [x_min_p, y_min_p, x_max_p, y_max_p]")
    
    x_min_p, y_min_p, x_max_p, y_max_p = percentages
    
    x1 = int(round(x_min_p * width / 100.0))
    y1 = int(round(y_min_p * height / 100.0))
    x2 = int(round(x_max_p * width / 100.0))
    y2 = int(round(y_max_p * height / 100.0))
    
    return x1, y1, x2, y2

def main():
    parser = argparse.ArgumentParser(description='Convert vision model percentage outputs to pixel coordinates')
    parser.add_argument('--width', type=int, required=True, help='Image width in pixels')
    parser.add_argument('--height', type=int, required=True, help='Image height in pixels')
    parser.add_argument('--percentages', type=str, help='Comma-separated percentages (e.g., "8,22,18,28")')
    
    args = parser.parse_args()
    
    # Read percentages from stdin if not provided as argument
    if args.percentages is None:
        line = sys.stdin.readline().strip()
        if not line:
            print("Error: No percentages provided. Use --percentages or pipe to stdin.", file=sys.stderr)
            sys.exit(1)
        percentages_str = line
    else:
        percentages_str = args.percentages
    
    try:
        percentages = [float(p.strip()) for p in percentages_str.split(',')]
    except ValueError:
        print("Error: Percentages must be comma-separated numbers.", file=sys.stderr)
        sys.exit(1)
    
    try:
        x1, y1, x2, y2 = convert_percent_to_pixels(args.width, args.height, percentages)
        # Output as comma-separated values for easy use
        print(f"{x1},{y1},{x2},{y2}")
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()