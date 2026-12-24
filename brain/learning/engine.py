class LearningEngine:
    def __init__(self,memory): self.memory=memory
    def learn_experience(self,content,outcome=""):
        if not isinstance(content,str) or not content.strip(): raise ValueError("experience content is empty")
        eid=self.memory.add_event("experience",content,{"outcome":outcome,"status":"unreviewed"})
        return {"event_id":eid,"status":"stored_for_review","note":"تجربه ذخیره شد؛ تا زمان بررسی، حقیقت قطعی محسوب نمی‌شود."}
    def create_training_candidate(self,prompt,expected_answer,source="user"):
        if not prompt.strip() or not expected_answer.strip(): raise ValueError("prompt and expected answer are required")
        cid=self.memory.add_candidate(prompt,expected_answer,source)
        return {"id":cid,"status":"pending_review"}
    def submit_feedback(self,user_message,bad_answer,correction):
        if not all(isinstance(x,str) and x.strip() for x in (user_message,bad_answer,correction)):
            raise ValueError("message, previous answer and correction are required")
        fid=self.memory.add_feedback(user_message,bad_answer,correction)
        return {"id":fid,"status":"pending_review","note":"اصلاح ثبت شد؛ بعد از تأیید انسانی وارد بازیابی پاسخ می‌شود."}
