class TeacherInterface:
    """Provider-neutral interface. No external provider is contacted in v0.1."""
    def __init__(self):
        self.providers = {}

    def register(self, name, adapter):
        self.providers[name] = adapter

    def available(self):
        return list(self.providers.keys())

    def ask(self, provider_name, prompt):
        if provider_name not in self.providers:
            return {"status": "unavailable",
                    "message": "هیچ آداپتور معلمی ثبت نشده است."}
        return self.providers[provider_name].ask(prompt)
