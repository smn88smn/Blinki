from pathlib import Path
import json
from server.local_api import run_server
from brain.core.orchestrator import Brain
BASE_DIR=Path(__file__).resolve().parent
if __name__=='__main__':
    settings=json.loads((BASE_DIR/'config'/'settings.json').read_text(encoding='utf-8'))
    brain=Brain(BASE_DIR)
    print('='*56); print(' EVOLVE 0.5.0 | Cognitive Local Brain'); print(' Modules: 13 | Persistent SQLite | Supervised Learning'); print(f" Dashboard: http://{settings['host']}:{settings['port']}/"); print(' Press CTRL+C to stop.'); print('='*56)
    run_server(brain,settings['host'],settings['port'],settings.get('max_request_bytes',1048576))
