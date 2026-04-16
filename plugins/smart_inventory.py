import re
import json
import os
import sys
from plugins.db import db
from plugins.inventory import inventory_manager

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mcp'))
from zhipuai import ZhipuAI

class SmartInventoryAI:
    def __init__(self):
        self.db = db
        self.inventory_manager = inventory_manager
        self.api_key = os.environ.get('ZHIPUAI_API_KEY', '7ba9e35aa3a84bb5905d7ef8497f01a7.LL93WimLKS2m7lpS')
        self.client = ZhipuAI(api_key=self.api_key)
    
    def get_all_materials_info(self):
        """获取所有物料信息用于AI理解"""
        materials = self.db.get_all_materials()
        materials_list = []
        for material in materials:
            materials_list.append({
                'id': material[0],
                'barcode': material[1],
                'name': material[3],
                'nickname': material[4],
                'current_stock': material[10],
                'unit': material[8]
            })
        return materials_list
    
    def extract_intent_with_ai(self, user_input):
        """使用AI提取用户意图"""
        materials_info = self.get_all_materials_info()
        
        system_prompt = """你是一个智能出入库助手。请分析用户输入，提取出入库意图，并以JSON格式返回结果。

当前数据库中的物料列表：
{materials_list}

请返回以下格式的JSON（不要包含其他文字）：
{{
    "action": "in|out|unknown",  // in表示入库，out表示出库，unknown表示无法识别
    "material_name": "物料名称",   // 从用户输入中提取的物料名称
    "quantity": 数量,             // 提取的数量，默认为1
    "confidence": 0-1,            // 识别的置信度
    "matched_material": {{         // 匹配到的物料，如果没匹配到则为null
        "id": 物料ID,
        "name": "物料名称",
        "current_stock": 当前库存
    }},
    "message": "给用户的回复信息"
}}

注意：
1. 必须严格按照JSON格式返回
2. 如果有多个匹配，选择最合适的一个
3. 如果无法识别，action设为unknown
4. 数量如果用户没说，默认设为1
"""
        
        materials_str = json.dumps(materials_info, ensure_ascii=False, indent=2)
        system_prompt = system_prompt.format(materials_list=materials_str)
        
        try:
            response = self.client.chat.completions.create(
                model="GLM-4-Flash-250414",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_input}
                ],
                temperature=0.1
            )
            
            ai_response = response.choices[0].message.content
            
            json_match = re.search(r'\{[\s\S]*\}', ai_response)
            if json_match:
                result = json.loads(json_match.group())
                return result
            else:
                return {
                    "action": "unknown",
                    "message": "无法理解您的意图，请重新描述"
                }
        except Exception as e:
            return {
                "action": "unknown",
                "message": f"解析出错: {str(e)}"
            }
    
    def process_user_input(self, user_input):
        """处理用户输入"""
        ai_result = self.extract_intent_with_ai(user_input)
        
        if ai_result.get('action') == 'unknown':
            return {
                'success': False,
                'type': 'chat',
                'message': ai_result.get('message', '无法理解您的意图'),
                'commands': []
            }
        
        action = ai_result.get('action')
        matched_material = ai_result.get('matched_material')
        
        if not matched_material:
            return {
                'success': False,
                'type': 'chat',
                'message': '未找到匹配的物料，请确认物料名称',
                'commands': []
            }
        
        command = {
            'id': f'cmd_{int(os.times()[4])}',
            'type': action,
            'material_id': matched_material['id'],
            'material_name': matched_material['name'],
            'quantity': ai_result.get('quantity', 1),
            'operator': '管理员',
            'remark': '',
            'selected': True,
            'executed': False
        }
        
        action_text = '入库' if action == 'in' else '出库'
        message = f"好的，我理解您要{action_text} {command['quantity']} 个 {command['material_name']}。\n请确认以下操作："
        
        return {
            'success': True,
            'type': 'command',
            'message': message,
            'commands': [command]
        }
    
    def execute_commands(self, commands):
        """执行选中的命令"""
        results = []
        for cmd in commands:
            if not cmd.get('selected') or cmd.get('executed'):
                continue
            
            material_id = cmd['material_id']
            quantity = cmd['quantity']
            operator = cmd.get('operator', '管理员')
            remark = cmd.get('remark', '')
            
            if cmd['type'] == 'in':
                result, message = self.inventory_manager.add_inventory(material_id, quantity, operator, remark)
                action = '入库'
            else:
                result, message = self.inventory_manager.remove_inventory(material_id, quantity, operator, remark)
                action = '出库'
            
            results.append({
                'id': cmd['id'],
                'success': result,
                'message': message,
                'action': action,
                'material_name': cmd['material_name'],
                'quantity': quantity
            })
        
        return results

smart_inventory = SmartInventoryAI()
