"""LLM-backed tool selector with an offline deterministic stub for tests and local runs."""
import json, os

TOOLS={
 'inspect_constraints':'Read current scene limits, start/goal and obstacles.',
 'update_constraints':'Apply natural language changes to the current session.',
 'resolve_scene':'Resolve a scene reference such as Case B.',
 'generate_candidates':'Generate deterministic geometric candidate routes.',
 'validate_routes':'Validate entire candidate segments and constraints.',
 'calculate_metrics':'Calculate route length and minimum clearance.',
 'check_diversity':'Check sampled route separation.',
 'rank_routes':'Rank validated routes using the selected preference.',
 'check_infeasibility':'Check only mathematically provable infeasibility.'}

class AgentClient:
    def __init__(self,stub=False):
        self.provider='stub' if stub else os.getenv('LLM_PROVIDER','groq').lower()
        self.model=os.getenv('LLM_MODEL','')
    def select_action(self,request,available_tools,context=None):
        if self.provider=='stub':
            t=request.lower()
            if context and context.get('scene_id')=='C':return {'tool':'check_infeasibility','preference':'shortest'}
            if any(x in t for x in ('case ','altitude','clearance','distance limit')) and context and not context.get('updated'):
                return {'tool':'update_constraints','preference':'clearance' if 'clearance' in t else 'shortest'}
            return {'tool':'generate_candidates','preference':'clearance' if 'clearance' in t else 'shortest'}
        if self.provider not in ('groq','openai','ollama'):raise RuntimeError('Unsupported LLM_PROVIDER')
        if not self.model:raise RuntimeError('LLM_MODEL must be configured for live LLM use')
        if self.provider=='groq' and not os.getenv('GROQ_API_KEY'):raise RuntimeError('GROQ_API_KEY is required for Groq')
        from openai import OpenAI
        base=os.getenv('LLM_BASE_URL','https://api.groq.com/openai/v1') if self.provider!='ollama' else os.getenv('OLLAMA_BASE_URL','http://localhost:11434').rstrip('/')+'/v1'
        key=os.getenv('GROQ_API_KEY','') if self.provider=='groq' else os.getenv('OPENAI_API_KEY','ollama')
        client=OpenAI(base_url=base,api_key=key or 'not-required')
        funcs=[{'type':'function','function':{'name':name,'description':TOOLS[name],'parameters':{'type':'object','properties':{'strategy':{'type':'integer','minimum':0}},'additionalProperties':False}}} for name in available_tools if name in TOOLS]
        error=None
        for _ in range(3):
            try:
                resp=client.chat.completions.create(model=self.model,messages=[{'role':'system','content':'You are a navigation planning agent. Select exactly one listed tool based on the request and current context. Geometry and route validity are computed by deterministic tools; never assert them yourself. Prefer updating or resolving requested constraints before generating candidates, then validate, check diversity, and rank.'},{'role':'user','content':json.dumps({'request':request,'context':context or {},'tools':TOOLS},ensure_ascii=False)}],tools=funcs,tool_choice='required')
                calls=resp.choices[0].message.tool_calls
                if not calls:raise ValueError('LLM returned no tool call')
                name=calls[0].function.name
                if name not in available_tools:raise ValueError('LLM selected an unavailable tool')
                return {'tool':name,**json.loads(calls[0].function.arguments)}
            except Exception as exc:error=exc
        raise RuntimeError(f'LLM tool selection failed after 3 tries: {error}')
