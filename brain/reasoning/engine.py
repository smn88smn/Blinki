class ReasoningEngine:
    """Explainable retrieval-based starter reasoning; not a trained language model."""
    def respond(self,text,context):
        t=text.strip(); low=t.lower()
        if any(x in low for x in ("سلام","درود","hello","hi")):
            return {"reply":"سلام. من EVOLVE هستم. پیام تو را دریافت کردم و می‌توانم از حافظه و دانش تأییدشده برای پاسخ‌های مرتبط استفاده کنم.","confidence":0.92,"mode":"rule_and_memory"}
        if any(x in low for x in ("کی هستی","خودت","who are you")):
            return {"reply":"من EVOLVE هستم؛ یک سامانه ماژولار در حال توسعه با حافظه پایدار، بازیابی اطلاعات و یادگیری تحت نظارت. هنوز مدل زبانی آموزش‌دیده یا استدلال عمومی در من فعال نیست.","confidence":0.99,"mode":"self_description"}
        corrections=[x for x in context if x.get('type')=='correction']
        if corrections:
            c=corrections[0]
            return {"reply":"بر اساس اصلاحی که قبلاً تأیید شده، پاسخ مرتبط این است: "+c['answer'],"confidence":min(0.82,0.5+c['score']*0.25),"mode":"approved_correction"}
        facts=[x for x in context if x.get('type')=='knowledge' and x.get('status')=='verified']
        if facts:
            f=facts[0]
            return {"reply":"در دانش تأییدشده‌ام این مورد را پیدا کردم («"+f['title']+"»):\n"+f['content'],"confidence":min(0.88,0.55+f['score']*0.2),"mode":"verified_knowledge"}
        if context:
            snippets=[]
            for item in context[:3]:
                val=item.get('content') or item.get('title') or item.get('answer') or ''
                if val: snippets.append(val[:220])
            return {"reply":"چند یادداشت مرتبط در حافظه پیدا کردم، اما هنوز دانش تأییدشده‌ای که پاسخ قطعی بدهد ندارم.\n\n"+"\n---\n".join(snippets)+"\n\nاگر پاسخ درست را می‌دانی، از بخش «اصلاح پاسخ» ثبتش کن تا پس از تأیید در بازیابی‌های بعدی استفاده شود.","confidence":0.42,"mode":"retrieval_only"}
        return {"reply":"این موضوع را هنوز نمی‌دانم. پیام را دریافت کردم، اما برای جلوگیری از ساختن پاسخ نادرست، حدس نمی‌زنم. می‌توانی اطلاعات معتبر را در بخش ثبت دانش اضافه کنی یا پاسخ من را اصلاح کنی.","confidence":0.18,"mode":"unknown_with_abstention"}
