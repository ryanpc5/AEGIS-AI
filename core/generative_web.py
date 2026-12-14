import threading
from flask import jsonify, render_template, request, session
from config import DATA_DIR
from core.ethics import EthicsEngine
from core.language import LanguageIntelligence
from core.generative import Engine

def register_generative_routes(app,authenticated,operation_lock):
    state={'status':'IDLE'}; guard=threading.Lock()
    def engine():
        e=EthicsEngine(); return Engine(DATA_DIR/'generative',e.is_shutdown,e.detect_private_information)
    def perform(fn):
        if not operation_lock.acquire(False): return jsonify(status='BUSY'),409
        try: return jsonify(fn(engine()))
        except ValueError as e: return jsonify(status='INVALID',message=str(e)),400
        except Exception: app.logger.exception('Generative operation failed'); return jsonify(status='ERROR'),500
        finally: operation_lock.release()
    @app.get('/generative')
    @authenticated
    def gen_page(): return render_template('generative.html',csrf=session['csrf'])
    @app.get('/api/generative/status')
    @authenticated
    def gen_status():
        with guard: result=dict(state)
        result['shutdown']=EthicsEngine().is_shutdown(); result['checkpoint']=(DATA_DIR/'generative'/'model.pt').exists(); return jsonify(result)
    @app.post('/api/generative/train')
    @authenticated
    def gen_train():
        d=request.get_json(silent=True); d=d if isinstance(d,dict) else {}; steps=d.get('steps')
        if d.get('confirm') is not True or type(steps)!=int or not 1<=steps<=500: return jsonify(status='INVALID'),400
        if EthicsEngine().is_shutdown(): return jsonify(status='STOPPED'),409
        if not operation_lock.acquire(False): return jsonify(status='BUSY'),409
        with guard: state.clear(); state['status']='TRAINING'
        def worker():
            try: result=engine().train(steps,True)
            except Exception: app.logger.exception('Training failed'); result={'status':'ERROR'}
            finally:
                with guard: state.clear(); state.update(result)
                operation_lock.release()
        threading.Thread(target=worker,daemon=True).start(); return jsonify(status='STARTED')
    @app.post('/api/generative/generate')
    @authenticated
    def gen_generate():
        d=request.get_json(silent=True); d=d if isinstance(d,dict) else {}
        def run(e):
            prompt=d.get('prompt'); result=e.generate(prompt,d.get('count',40),d.get('temperature',.8))
            if result['status']=='GENERATED' and d.get('knowledge') is True and not e.stopped():
                result['separate_knowledge_response']=LanguageIntelligence().respond(prompt)
            return result
        return perform(run)
    @app.post('/api/generative/attention')
    @authenticated
    def gen_attention():
        d=request.get_json(silent=True); d=d if isinstance(d,dict) else {}; return perform(lambda e:e.attention(d.get('prompt')))
