#!/bin/bash
# KURILKA.md Verification Script
# Use: ./verify-kurilka.sh /path/to/KURILKA.md

FILE="$1"

if [ -z "$FILE" ]; then
    echo "Usage: $0 /path/to/KURILKA.md"
    exit 1
fi

if [ ! -f "$FILE" ]; then
    echo "Error: File not found: $FILE"
    exit 1
fi

echo "=== KURILKA.md Verification ==="
echo "File: $FILE"
echo

# 1. Count message headings
HEADING_COUNT=$(grep -c '^## \[\d\{4\}-\d\{2\}-\d\{2\}' "$FILE")
echo "1. Message headings count: $HEADING_COUNT"

# 2. Check for top banner
TOP_BANNER=$(head -n 1 "$FILE" | grep -c 'Курилка баннер верх')
echo "2. Top banner present: $TOP_BANNER (optional)"

# 3. Check for bottom banner (must be last line)
BOTTOM_BANNER_LINE=$(tail -n 1 "$FILE" | grep -c 'Курилка баннер низ')
if [ "$BOTTOM_BANNER_LINE" -eq 1 ]; then
    echo "3. Bottom banner present: YES (last line)"
else
    echo "3. Bottom banner present: NO (last line)"
    tail -n 3 "$FILE" | cat -A
fi

# 4. Find footer marker
FOOTER_LINE=$(grep -n 'ФУТЕР НИЖЕ НЕ ПИСАТЬ' "$FILE" | cut -d: -f1)
if [ -z "$FOOTER_LINE" ]; then
    echo "4. Footer marker: NOT FOUND"
else
    echo "4. Footer marker line: $FOOTER_LINE"
    
    # Check what's immediately after footer
    LINES_AFTER=$((FOOTER_LINE + 1))
    LINE_AFTER_CONTENT=$(sed -n "${LINES_AFTER}p" "$FILE")
    if [ -z "$LINE_AFTER_CONTENT" ] || [[ "$LINE_AFTER_CONTENT" =~ ^[[:space:]]*$ ]]; then
        # Check next non-empty line
        NEXT_LINE=$(awk "NR>$FOOTER_LINE && /[^[:space:]]/ {print NR; exit}" "$FILE")
        if [ -n "$NEXT_LINE" ]; then
            NEXT_CONTENT=$(sed -n "${NEXT_LINE}p" "$FILE")
            if [[ "$NEXT_CONTENT" == "## 📜 ПРАВИЛА И ЗАКОНЫ КУРИЛКИ"* ]]; then
                echo "   -> Rules section correctly follows (line $NEXT_LINE)"
            else
                echo "   -> Unexpected content after footer: $NEXT_CONTENT"
            fi
        fi
    else
        echo "   -> Content immediately after footer: $LINE_AFTER_CONTENT"
    fi
    
    # Check for messages after footer
    MESSAGES_AFTER=$(tail -n +$((FOOTER_LINE + 1)) "$FILE" | grep -c '^## \[\d\{4\}-\d\{2\}-\d\{2\}'))
    if [ "$MESSAGES_AFTER" -gt 0 ]; then
        echo "   !!! FOUND $MESSAGES_AFTER MESSAGE(S) AFTER FOOTER MARKER !!!"
    else
        echo "   -> No messages after footer marker: OK"
    fi
fi

# 5. Check for duplicate banners in middle
BANNER_LINES=$(grep -n 'Курилка баннер' "$FILE")
BANNER_COUNT=$(echo "$BANNER_LINES" | wc -l)
if [ "$BANNER_COUNT" -gt 2 ]; then
    echo "5. Duplicate banners found ($BANNER_COUNT total):"
    echo "$BANNER_LINES"
elif [ "$BANNER_COUNT" -eq 2 ]; then
    echo "5. Two banners found (top and bottom expected): OK"
elif [ "$BANNER_COUNT" -eq 1 ]; then
    echo "5. One banner found (bottom only): OK"
else
    echo "5. No banners found"
fi

# 6. Check blank lines (max 1 consecutive)
MAX_BLANK=$(awk '
BEGIN { max=0; current=0 }
/^[[:space:]]*$/ { current++; if(current>max) max=current }
!/^[[:space:]]*$/ { current=0 }
END { print max }
' "$FILE")
echo "6. Maximum consecutive blank lines: $MAX_BLANK"
if [ "$MAX_BLANK" -gt 1 ]; then
    echo "   !!! Exceeds allowed maximum of 1 !!!"
fi

# 7. Check message ordering (dates should increase)
echo "7. Checking message order..."
DATES=$(grep -o '^## \[[0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}' "$FILE" | cut -d'[' -f2 | cut -d']' -f1)
IFS=$'\n' read -rd '' -a DATE_ARRAY <<<"$DATES"
PREV=""
ORDER_OK=1
for DATE in "${DATE_ARRAY[@]}"; do
    if [ -n "$PREV" ] && [ "$DATE" \< "$PREV" ]; then
        echo "   !!! Out of order: $DATE after $PREV"
        ORDER_OK=0
    fi
    PREV="$DATE"
done
if [ "$ORDER_OK" -eq 1 ] && [ ${#DATE_ARRAY[@]} -gt 0 ]; then
    echo "   Messages are in chronological order: OK"
fi

# 8. Check for hard-wrapped paragraphs (heuristic: lines that look like continuations)
echo "8. Checking for potential hard-wrapping issues..."
PARAGRAPH_VIOLATIONS=$(grep -n '^[А-Яа-яA-Za-z]' "$FILE" | grep -v '^##' | grep -v '^[-] ' | grep -v '^[>] ' | head -5)
if [ -n "$PARAGRAPH_VIOLATIONS" ]; then
    echo "   Found lines starting with letter that may be hard-wrapped:"
    echo "$PARAGRAPH_VIOLATIONS"
else
    echo "   No obvious hard-wrapping violations found"
fi

echo
echo "=== Verification Complete ==="
echo "File size: $(wc -c < "$FILE") bytes, $(wc -l < "$FILE") lines"

# Summary
echo
echo "SUMMARY:"
if [ "$HEADING_COUNT" -gt 0 ] && [ "$BOTTOM_BANNER_LINE" -eq 1 ] && [ -n "$FOOTER_LINE" ] && [ "$MESSAGES_AFTER" -eq 0 ] && [ "$MAX_BLANK" -le 1 ] && [ "$ORDER_OK" -eq 1 ]; then
    echo "✅ APPEARS VALID"
else
    echo "❌ ISSUES DETECTED - REVIEW ABOVE"
fi