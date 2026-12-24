class Planner:
    def make_plan(self, goal):
        return {"goal": goal, "steps": [
            "هدف را دقیق تعریف کن",
            "اطلاعات و محدودیت‌ها را جمع‌آوری کن",
            "راه‌حل را در محیط کم‌خطر آزمایش کن",
            "نتیجه را ارزیابی و ثبت کن"
        ], "requires_approval": True}
