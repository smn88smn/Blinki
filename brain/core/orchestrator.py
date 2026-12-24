from brain.memory.store import MemoryStore
from brain.language.processor import LanguageProcessor
from brain.perception.input_processor import InputProcessor
from brain.reasoning.engine import ReasoningEngine
from brain.planning.planner import Planner
from brain.learning.engine import LearningEngine
from brain.knowledge.manager import KnowledgeManager
from brain.teachers.interface import TeacherInterface
from brain.evaluation.evaluator import Evaluator
from brain.tools.registry import ToolRegistry
from brain.safety.controller import SafetyController
from brain.neural.trainer import NeuralTrainer
from brain.models.provider import LocalModelProvider, ModelError
from brain.documents.ingestor import DocumentIngestor
from brain.neural.architecture import DecoderConfig
import json

class Brain:
    def __init__(self,base_dir):
        self.base_dir=base_dir; data=base_dir/'data'; data.mkdir(exist_ok=True)
        self.memory=MemoryStore(data/'evolve.sqlite3'); self.language=LanguageProcessor(); self.perception=InputProcessor()
        self.reasoning=ReasoningEngine(); self.planner=Planner(); self.learning=LearningEngine(self.memory)
        self.knowledge=KnowledgeManager(self.memory); self.teachers=TeacherInterface(); self.evaluation=Evaluator()
        self.tools=ToolRegistry(); self.safety=SafetyController(); self.neural=NeuralTrainer(self.memory)
        self.model_config_path=data/'model_config.json'
        self.model_config=self._load_model_config()
        self.model=LocalModelProvider(self.model_config)
        self.documents=DocumentIngestor(self.knowledge)
    def _load_model_config(self):
        if self.model_config_path.exists():
            try: return json.loads(self.model_config_path.read_text(encoding='utf-8'))
            except Exception: pass
        return {"enabled":False,"provider":"ollama","base_url":"http://127.0.0.1:11434","model":"","api_key":"","timeout":45}
    def configure_model(self,config):
        allowed={"enabled","provider","base_url","model","api_key","timeout"}
        clean={k:v for k,v in config.items() if k in allowed}
        provider=clean.get("provider",self.model_config.get("provider","ollama"))
        if provider not in {"ollama","llama_cpp","openai_compatible"}: raise ValueError("unsupported_provider")
        url=clean.get("base_url",self.model_config.get("base_url","")).strip()
        model=clean.get("model",self.model_config.get("model","")).strip()
        if clean.get("enabled") and (not url.startswith(("http://127.0.0.1","http://localhost","http://192.168.","http://10.","https://")) or not model):
            raise ValueError("model_endpoint_or_name_invalid")
        cfg={**self.model_config,**clean,"provider":provider,"base_url":url,"model":model}
        cfg["enabled"]=bool(cfg.get("enabled"))
        cfg["timeout"]=max(3,min(int(cfg.get("timeout",45)),120))
        self.model_config_path.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding="utf-8")
        try: self.model_config_path.chmod(0o600)
        except OSError: pass
        self.model_config=cfg; self.model=LocalModelProvider(cfg)
        return self.model_status()
    def probe_model(self):
        return self.model.probe()
    def list_models(self):
        return {"models": self.model.list_models()}
    def model_status(self):
        return {"enabled":self.model.enabled(),"provider":self.model_config.get("provider"),
                "base_url":self.model_config.get("base_url"),"model":self.model_config.get("model"),
                "api_key_set":bool(self.model_config.get("api_key"))}
    def chat(self,message):
        text=self.language.normalize(message)
        if not text: raise ValueError('message is empty')
        observed=self.perception.process_text(text)
        context=self.memory.search(text,limit=6)
        if self.model.enabled():
            try:
                answer=self.model.generate(observed['text'],context)
                result={"reply":answer,"confidence":0.65,"mode":"local_model"}
            except ModelError as exc:
                result=self.reasoning.respond(observed['text'],context)
                result["notice"]="مدل محلی در دسترس نبود؛ پاسخ پایه ارائه شد. علت: "+str(exc)
        else:
            result=self.reasoning.respond(observed['text'],context)
        eid=self.memory.add_event('user_message',text,{'source':'local_dashboard'})
        self.memory.add_event('assistant_response',result['reply'],{'confidence':result['confidence'],'mode':result['mode'],'reply_to':eid})
        return {**result,'context_used':len(context),'memory_items':self.memory.count_events(),'notice':result.get('notice','موتور پایه بازیابی و قواعد شفاف دارد؛ مدل زبانی آموزش‌دیده نیست.')}
    def status(self):
        return {'name':'EVOLVE','version':'0.5.0','modules':['core','reasoning','memory','learning','perception','language','planning','knowledge','teachers','evaluation','tools','safety','neural'],'counts':self.memory.counts(),'memory_items':self.memory.count_events(),'knowledge_items':self.memory.count_knowledge(),'learning_mode':'hybrid','autonomy':'supervised','neural_training':self.neural.status(),'neural_architecture':DecoderConfig().report(),'model':self.model_status()}
