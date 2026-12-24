class KnowledgeManager:
    STATUSES={"unverified","verified","rejected","needs_review"}
    def __init__(self,memory): self.memory=memory
    def add(self,title,content,status="unverified"):
        if not isinstance(title,str) or not isinstance(content,str) or not title.strip() or not content.strip(): raise ValueError("title and content are required")
        if status not in self.STATUSES: raise ValueError("invalid knowledge status")
        return {"id":self.memory.add_knowledge(title.strip(),content.strip(),status),"status":status}
    def review(self,item_id,status):
        if status not in {"verified","rejected","needs_review"}: raise ValueError("invalid review status")
        return {"updated":self.memory.set_knowledge_status(item_id,status),"status":status}
