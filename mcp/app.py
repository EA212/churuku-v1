from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import logging
from agent import MCPAgent

# 配置日志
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

app = Flask(__name__)
CORS(app)

# 从环境变量获取API密钥
API_KEY = os.environ.get('ZHIPUAI_API_KEY')
if not API_KEY:
    API_KEY = ''

# 创建MCP智能体实例
agent = MCPAgent(API_KEY)

@app.route('/api/chat', methods=['POST'])
def chat():
    """处理用户聊天请求"""
    data = request.json
    user_input = data.get('message')
    if not user_input:
        logger.error('Missing message parameter')
        return jsonify({'error': 'Missing message parameter'}), 400
    
    logger.info(f'Received user input: {user_input}')
    
    try:
        # 调用agent的增强版方法，获取详细信息
        response, tool_calls = agent.process_request_with_details(user_input)
        logger.info(f'Generated response: {response}')
        return jsonify({
            'response': response,
            'tool_calls': tool_calls
        })
    except Exception as e:
        logger.error(f'Error processing request: {str(e)}')
        return jsonify({'error': str(e)}), 500

@app.route('/api/tools', methods=['GET'])
def get_tools():
    """获取可用工具列表"""
    tools = [
        "get_all_materials: 获取所有物料信息",
        "get_material_by_id: 根据ID获取物料信息",
        "add_material: 添加物料",
        "update_material: 更新物料信息",
        "delete_material: 删除物料",
        "add_inventory: 入库操作",
        "remove_inventory: 出库操作",
        "get_inventory_status: 获取物料库存状态",
        "get_inventory_logs: 获取出入库记录",
        "backup_database: 备份数据库",
        "export_excel: 导出Excel"
    ]
    return jsonify({'tools': tools})

if __name__ == '__main__':
    app.run(debug=True, port=5001, use_reloader=False)