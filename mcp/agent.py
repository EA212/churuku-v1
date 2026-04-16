import os
import sys
import logging
import re
import time
from zhipuai import ZhipuAI
import json

log_dir = os.path.dirname(os.path.abspath(__file__))
log_file = os.path.join(log_dir, 'agent.log')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import FuzzySearchTool

class ConversationSession:
    def __init__(self, session_id):
        self.session_id = session_id
        self.history = []
        self.last_activity = time.time()
        self.created_at = time.time()

class MCPAgent:
    def __init__(self, api_key):
        self.client = ZhipuAI(api_key=api_key)
        self.search_keywords = ['多少', '库存', '找', '查', '查询', '搜索', '有没有', '有多少']
        self.material_keywords = ['螺丝', '螺母', '轴承', '垫片', '密封圈', '齿轮', '皮带', '电机', '泵', '阀']
        self.sessions = {}
        self.max_history_length = 10
        self.max_sessions = 3
        self.session_timeout = 180  # 3分钟超时
    
    def _extract_material_keyword(self, user_input):
        for keyword in self.material_keywords:
            if keyword in user_input:
                return keyword
        
        for keyword in self.search_keywords:
            if keyword in user_input:
                parts = user_input.split(keyword)
                if len(parts) > 0 and parts[0].strip():
                    return parts[0].strip()
                if len(parts) > 1 and parts[1].strip():
                    return parts[1].strip()
        
        return None
    
    def _needs_search(self, user_input):
        for keyword in self.search_keywords:
            if keyword in user_input:
                return True
        for keyword in self.material_keywords:
            if keyword in user_input:
                return True
        return False
    
    def _get_or_create_session(self, session_id=None):
        if session_id and session_id in self.sessions:
            session = self.sessions[session_id]
            session.last_activity = time.time()
            return session, False
        
        if session_id:
            session = ConversationSession(session_id)
            self.sessions[session_id] = session
            self._cleanup_old_sessions()
            return session, True
        
        new_id = f"session_{int(time.time() * 1000)}"
        session = ConversationSession(new_id)
        self.sessions[new_id] = session
        self._cleanup_old_sessions()
        return session, True
    
    def _cleanup_old_sessions(self):
        if len(self.sessions) <= self.max_sessions:
            return
        
        sorted_sessions = sorted(self.sessions.values(), key=lambda s: s.last_activity)
        while len(self.sessions) > self.max_sessions:
            oldest = sorted_sessions.pop(0)
            del self.sessions[oldest.session_id]
    
    def get_sessions(self):
        return [
            {
                "id": s.session_id,
                "created_at": s.created_at,
                "last_activity": s.last_activity,
                "message_count": len(s.history),
                "is_expired": (time.time() - s.last_activity) > self.session_timeout
            }
            for s in sorted(self.sessions.values(), key=lambda s: s.last_activity, reverse=True)
        ]
    
    def get_session(self, session_id):
        return self.sessions.get(session_id)
    
    def process_request(self, user_input, session_id=None):
        response, _, _ = self.process_request_with_details(user_input, session_id)
        return response
    
    def _add_to_history(self, session, role, content):
        session.history.append({"role": role, "content": content})
        if len(session.history) > self.max_history_length * 2:
            session.history = session.history[-self.max_history_length * 2:]
        logger.info(f'Conversation history now has {len(session.history)} messages for session {session.session_id}')
    
    def process_request_with_details(self, user_input, session_id=None):
        logger.info(f'Processing request: {user_input}, session_id: {session_id}')
        
        session, is_new = self._get_or_create_session(session_id)
        
        tool_calls = []
        context = ''
        
        if self._needs_search(user_input):
            keyword = self._extract_material_keyword(user_input)
            if keyword:
                logger.info(f'Extracted keyword: {keyword}, performing search...')
                
                try:
                    search_results = FuzzySearchTool.search_inventory(keyword, limit=5)
                    logger.info(f'Search results: {search_results}')
                    
                    tool_call = {
                        "name": "fuzzy_search_inventory",
                        "arguments": {"keyword": keyword, "limit": 5},
                        "result": search_results
                    }
                    tool_calls.append(tool_call)
                    
                    if search_results:
                        context = '\n'.join([
                            f"【{item['name']}】库存: {item['current_stock']}{item['unit']} (相似度: {item['similarity']})"
                            for item in search_results
                        ])
                    else:
                        context = f"未找到与 '{keyword}' 相关的物料库存信息"
                except Exception as e:
                    logger.error(f'Search error: {e}')
                    tool_call = {
                        "name": "fuzzy_search_inventory",
                        "arguments": {"keyword": keyword, "limit": 5},
                        "error": str(e)
                    }
                    tool_calls.append(tool_call)
        
        messages = self._build_messages(session, user_input, context)
        
        try:
            response = self.client.chat.completions.create(
                model="GLM-4-Flash-250414",
                messages=messages
            )
            logger.info('Received response from ZhipuAI API')
            ai_response = response.choices[0].message.content
            
            self._add_to_history(session, "user", user_input)
            self._add_to_history(session, "assistant", ai_response)
            
            return ai_response, tool_calls, session.session_id
        except Exception as e:
            logger.error(f'Error calling ZhipuAI API: {str(e)}')
            raise
    
    def process_request_stream(self, user_input, session_id=None):
        logger.info(f'Processing request (stream): {user_input}, session_id: {session_id}')
        
        session, is_new = self._get_or_create_session(session_id)
        
        tool_calls = []
        context = ''
        
        if self._needs_search(user_input):
            keyword = self._extract_material_keyword(user_input)
            if keyword:
                logger.info(f'Extracted keyword: {keyword}, performing search...')
                
                try:
                    search_results = FuzzySearchTool.search_inventory(keyword, limit=5)
                    logger.info(f'Search results: {search_results}')
                    
                    tool_call = {
                        "name": "fuzzy_search_inventory",
                        "arguments": {"keyword": keyword, "limit": 5},
                        "result": search_results
                    }
                    tool_calls.append(tool_call)
                    
                    if tool_calls:
                        yield json.dumps({"type": "tool_calls", "data": tool_calls}) + "\n"
                    
                    if search_results:
                        context = '\n'.join([
                            f"【{item['name']}】库存: {item['current_stock']}{item['unit']} (相似度: {item['similarity']})"
                            for item in search_results
                        ])
                    else:
                        context = f"未找到与 '{keyword}' 相关的物料库存信息"
                except Exception as e:
                    logger.error(f'Search error: {e}')
                    tool_call = {
                        "name": "fuzzy_search_inventory",
                        "arguments": {"keyword": keyword, "limit": 5},
                        "error": str(e)
                    }
                    tool_calls.append(tool_call)
                    if tool_calls:
                        yield json.dumps({"type": "tool_calls", "data": tool_calls}) + "\n"
        
        messages = self._build_messages(session, user_input, context)
        
        yield json.dumps({"type": "session_id", "data": session.session_id}) + "\n"
        
        ai_response = ''
        try:
            stream = self.client.chat.completions.create(
                model="GLM-4-Flash-250414",
                messages=messages,
                stream=True
            )
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    ai_response += chunk.choices[0].delta.content
                    yield json.dumps({"type": "content", "data": chunk.choices[0].delta.content}) + "\n"
            
            self._add_to_history(session, "user", user_input)
            self._add_to_history(session, "assistant", ai_response)
            
        except Exception as e:
            logger.error(f'Error calling ZhipuAI API (stream): {str(e)}')
            raise
    
    def _build_messages(self, session, user_input, context):
        if context:
            system_content = """你是一个物料库存管理助手。请根据提供的【库存信息】回答用户问题。

【库存信息】
{context}

请用友好的语言整理这些信息并回答用户。如果未找到相关信息，请如实告知。"""
            system_content = system_content.format(context=context)
        else:
            system_content = "你是一个物料库存管理助手。请友好地回答用户的问题。"
        
        messages = [{"role": "system", "content": system_content}]
        messages.extend(session.history)
        messages.append({"role": "user", "content": user_input})
        
        logger.info(f'Sending {len(messages)} messages to AI (including {len(session.history)} from history) for session {session.session_id}')
        
        return messages
