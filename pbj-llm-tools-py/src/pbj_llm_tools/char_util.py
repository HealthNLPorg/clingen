import unicodedata

# retain newline information via special markers
# while removing them for storage
# ( so you can load them later via pandas without parsing errors )

def encode_whitespace(text: str) -> str:
    return (
        text.replace("\n", "<cn>")
        .replace("\t", "<ct>")
        .replace("\f", "<cf>")
        .replace("\r", "<cr>")
    )

def decode_whitespace(text: str) -> str:
    return (
        text.replace("<cn>", "\n")
        .replace("<ct>", "\t")
        .replace("<cf>", "\f")
        .replace("<cr>", "\r")
    )

def unicode_to_ascii(text: str) -> str:
    # Separate ascii characters from non-ascii (accent) characters.
    normalized = unicodedata.normalize('NFKD', text)
    # Remove non-ascii (accent) characters.
    return normalized.encode('ASCII', 'ignore').decode('ASCII')
