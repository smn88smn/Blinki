class InputProcessor:
    """Initial text perception adapter. Image/audio adapters are future modules."""
    def process_text(self, text):
        return {"kind": "text", "text": text, "length": len(text)}
