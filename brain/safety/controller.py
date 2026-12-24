class SafetyController:
    """Default-deny approval gate for actions that affect external systems."""
    SENSITIVE = {"send_external_data", "screen_capture", "execute_action",
                 "modify_core", "publish_service"}

    def requires_approval(self, action):
        return action in self.SENSITIVE

    def authorize(self, action, user_approved=False):
        if self.requires_approval(action) and not user_approved:
            return {"allowed": False, "reason": "user_approval_required"}
        return {"allowed": True, "reason": "within_configured_policy"}
