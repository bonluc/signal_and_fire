# ─────────────────────────────────────────────────────────────
#  morse.py  —  Morse code table, encode/decode helpers
# ─────────────────────────────────────────────────────────────

MORSE_TABLE: dict[str, str] = {
    'A': '.-',   'B': '-...', 'C': '-.-.', 'D': '-..',  'E': '.',
    'F': '..-.', 'G': '--.',  'H': '....', 'I': '..',   'J': '.---',
    'K': '-.-',  'L': '.-..', 'M': '--',   'N': '-.',   'O': '---',
    'P': '.--.', 'Q': '--.-', 'R': '.-.',  'S': '...',  'T': '-',
    'U': '..-',  'V': '...-', 'W': '.--',  'X': '-..-', 'Y': '-.--',
    'Z': '--..',
    '0': '-----', '1': '.----', '2': '..---', '3': '...--', '4': '....-',
    '5': '.....', '6': '-....', '7': '--...', '8': '---..', '9': '----.',
}

REVERSE_TABLE: dict[str, str] = {v: k for k, v in MORSE_TABLE.items()}


def encode(text: str) -> str:
    """Return morse string for *text* with single spaces between symbols
    and triple spaces between letters (standard inter-letter gap)."""
    parts = []
    for ch in text.upper():
        if ch in MORSE_TABLE:
            parts.append(MORSE_TABLE[ch])
    return '   '.join(parts)


def decode(morse: str) -> str:
    """Decode a morse string (triple-space = letter boundary)."""
    result = ''
    for word in morse.split('     '):       # 5 spaces = word gap
        for symbol in word.split('   '):    # 3 spaces = letter gap
            result += REVERSE_TABLE.get(symbol, '?')
        result += ' '
    return result.strip()


def symbol_for(char: str) -> str:
    """Return the morse symbol (e.g. '.-') for a single character."""
    return MORSE_TABLE.get(char.upper(), '')
