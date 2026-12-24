import tempfile,unittest
from pathlib import Path
from brain.core.orchestrator import Brain
class BrainTests(unittest.TestCase):
 def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.brain=Brain(Path(self.tmp.name))
 def tearDown(self): self.tmp.cleanup()
 def test_chat_unknown_abstains(self):
  r=self.brain.chat('موضوع ناشناخته کاملاً خاص'); self.assertEqual(r['mode'],'unknown_with_abstention')
 def test_persian_normalization(self): self.assertEqual(self.brain.language.normalize('كي   سلام'),'کی سلام')
 def test_experience_persists(self):
  self.brain.learning.learn_experience('تجربه آزمون','موفق'); self.assertEqual(self.brain.memory.count_events(),1)
 def test_knowledge_verified_retrieval(self):
  self.brain.knowledge.add('پایتون','پایتون یک زبان برنامه‌نویسی است.','verified')
  r=self.brain.chat('پایتون چیست؟'); self.assertEqual(r['mode'],'verified_knowledge'); self.assertIn('زبان برنامه‌نویسی',r['reply'])
 def test_unverified_not_used_as_fact(self):
  self.brain.knowledge.add('مریخ','مریخ پنجمین سیاره است.','unverified')
  self.assertEqual(self.brain.chat('مریخ چیست؟')['mode'],'unknown_with_abstention')
 def test_feedback_requires_approval(self):
  f=self.brain.learning.submit_feedback('پایتون چیست؟','پاسخ غلط','زبان برنامه‌نویسی')
  self.assertEqual(self.brain.chat('پایتون چیست؟')['mode'],'unknown_with_abstention')
  self.brain.memory.review_feedback(f['id'],'approved')
  self.assertEqual(self.brain.chat('پایتون چیست؟')['mode'],'approved_correction')
 def test_training_candidate_persistent(self):
  c=self.brain.neural.add_candidate('سوال','جواب'); self.assertEqual(self.brain.memory.count('training_candidates'),1)
  self.brain.neural.review(c['id'],'approved'); self.assertEqual(self.brain.memory.count('training_candidates',"status='approved'"),1)
 def test_search_rank(self):
  self.brain.memory.add_event('note','آموزش پایتون و برنامه نویسی')
  self.assertTrue(self.brain.memory.search('پایتون آموزش'))
 def test_document_ingestion_pending(self):
  r=self.brain.documents.ingest_text('lesson.txt','این یک درس آزمایشی است.\nبخش دوم.')
  self.assertGreaterEqual(r['chunks'],1)
  self.assertEqual(self.brain.memory.list_knowledge()[0]['status'],'unverified')
 def test_model_disabled_by_default(self):
  self.assertFalse(self.brain.model.enabled())
 def test_model_config_validation(self):
  with self.assertRaises(ValueError):
   self.brain.configure_model({'enabled':True,'provider':'ollama','base_url':'file:///tmp','model':'x'})
 def test_status_modules(self): self.assertEqual(len(self.brain.status()['modules']),13)
if __name__=='__main__': unittest.main()
