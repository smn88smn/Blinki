class ToolRegistry:
    def __init__(self):
        self._tools = {}

    def register(self, name, function, description=""):
        self._tools[name] = {"function": function, "description": description}

    def list_tools(self):
        return [{"name": k, "description": v["description"]}
                for k, v in self._tools.items()]

    def call(self, name, *args, **kwargs):
        if name not in self._tools:
            raise KeyError("tool not registered")
        return self._tools[name]["function"](*args, **kwargs)
