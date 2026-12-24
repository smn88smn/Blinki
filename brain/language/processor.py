import re

class LanguageProcessor:
    ARABIC_MAP = str.maketrans({"ي":"ی", "ى":"ی", "ك":"ک", "ة":"ه", "ۀ":"ه"})
    def normalize(self, text):
        if not isinstance(text, str):
            raise TypeError("message must be a string")
        text = text.translate(self.ARABIC_MAP)
        text = re.sub(r"[\u064b-\u065f\u0670]", "", text)
        text = text.replace("ـ", "")
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def tokens(self, text):
        text = self.normalize(text).lower()
        return re.findall(r"[\w\u0600-\u06ff]+", text, flags=re.UNICODE)
