from flask import Flask, render_template, request, jsonify, Response
import os
import sys
import logging
import pandas as pd
from werkzeug.utils import secure_filename
from plugins.db import db
from plugins.inventory import inventory_manager
from plugins.export_excel import excel_exporter
from plugins.backup import db_backup
from plugins.data_editor import data_editor
from plugins.smart_inventory import smart_inventory
from plugins.excel_import import excel_importer
from apscheduler.schedulers.background import BackgroundScheduler

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mcp'))
from mcp.agent import MCPAgent

app = Flask(__name__)

# 从环境变量获取API密钥
API_KEY = os.environ.get('ZHIPUAI_API_KEY')
if not API_KEY:
    API_KEY = ''

# 创建MCP智能体实例
agent = MCPAgent(API_KEY)

# 事件总线类
class EventBus:
    def __init__(self):
        self._handlers = {}
    
    def on(self, event, handler):
        if event not in self._handlers:
            self._handlers[event] = []
        self._handlers[event].append(handler)
    
    def emit(self, event, *args, **kwargs):
        if event in self._handlers:
            for handler in self._handlers[event]:
                return handler(*args, **kwargs)
        return False, "Event not found"

# 创建事件总线实例
event_bus = EventBus()

# 注册事件处理函数
def handle_inventory_in(material_id, quantity, operator, remark):
    result, message = inventory_manager.add_inventory(material_id, quantity, operator, remark)
    return result, message

def handle_inventory_out(material_id, quantity, operator, remark):
    result, message = inventory_manager.remove_inventory(material_id, quantity, operator, remark)
    return result, message

# 注册事件
event_bus.on('inventory.in', handle_inventory_in)
event_bus.on('inventory.out', handle_inventory_out)

# 路由定义
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/add-parts')
def add_parts():
    return render_template('add-parts.html')

@app.route('/batch-add')
def batch_add():
    return render_template('batch-add.html')

@app.route('/test')
def test():
    return 'Test route works!'

@app.route('/in')
def inventory_in():
    return render_template('in.html')

@app.route('/out')
def inventory_out():
    return render_template('out.html')

@app.route('/query')
def query():
    materials = db.get_all_materials()
    return render_template('query.html', materials=materials)

@app.route('/log')
def log():
    logs = inventory_manager.get_inventory_logs()
    return render_template('log.html', logs=logs)

@app.route('/excel')
def excel():
    return render_template('excel.html')

@app.route('/backup')
def backup():
    return render_template('backup.html')

@app.route('/smart-inventory')
def smart_inventory_page():
    return render_template('smart-inventory.html')

@app.route('/batch-in')
def batch_in():
    return render_template('batch-in.html')

# API路由
@app.route('/api/add-material', methods=['POST'])
def api_add_material():
    data = request.json
    success = db.add_material(data)
    return jsonify({'success': success})

@app.route('/api/get-material/<barcode>', methods=['GET'])
def api_get_material(barcode):
    material = db.get_material_by_barcode(barcode)
    if material:
        return jsonify({
            'id': material[0],
            'barcode': material[1],
            'qrcode': material[2],
            'name': material[3],
            'nickname': material[4],
            'category': material[5],
            'machine': material[6],
            'material': material[7],
            'unit': material[8],
            'specification': material[9],
            'current_stock': material[11],
            'alert_stock': material[12],
            'shelf_number': material[13],
            'row_number': material[14],
            'grid_number': material[15],
            'remark': material[16]
        })
    else:
        return jsonify({'error': 'Material not found'})

@app.route('/api/inventory/in', methods=['POST'])
def api_inventory_in():
    data = request.json
    material_id = data.get('material_id')
    quantity = data.get('quantity')
    operator = data.get('operator')
    remark = data.get('remark')
    
    result, message = event_bus.emit('inventory.in', material_id, quantity, operator, remark)
    return jsonify({'success': result, 'message': message})

@app.route('/api/inventory/out', methods=['POST'])
def api_inventory_out():
    data = request.json
    material_id = data.get('material_id')
    quantity = data.get('quantity')
    operator = data.get('operator')
    remark = data.get('remark')
    
    result, message = event_bus.emit('inventory.out', material_id, quantity, operator, remark)
    return jsonify({'success': result, 'message': message})

@app.route('/api/get-all-materials', methods=['GET'])
def api_get_all_materials():
    materials = db.get_all_materials()
    materials_list = []
    for material in materials:
        materials_list.append({
            'id': material[0],
            'barcode': material[1],
            'name': material[3],
            'current_stock': material[11],
            'alert_stock': material[12]
        })
    return jsonify(materials_list)

@app.route('/api/get-all-materials-full', methods=['GET'])
def api_get_all_materials_full():
    materials = data_editor.get_all_materials_full()
    return jsonify(materials)

@app.route('/api/update-material/<int:material_id>', methods=['POST'])
def api_update_material(material_id):
    data = request.json
    success, message = data_editor.update_material_multiple_fields(material_id, data)
    return jsonify({'success': success, 'message': message})

@app.route('/api/delete-material/<int:material_id>', methods=['DELETE', 'POST'])
def api_delete_material(material_id):
    success = db.delete_material(material_id)
    return jsonify({'success': success})

@app.route('/api/batch-add-materials', methods=['POST'])
def api_batch_add_materials():
    data = request.json
    materials = data.get('materials', [])
    success, success_count, failed_count = db.batch_add_materials(materials)
    return jsonify({'success': success, 'success_count': success_count, 'failed_count': failed_count})

@app.route('/api/excel-import', methods=['POST'])
def api_excel_import():
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': '没有文件上传'})
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'message': '没有选择文件'})
        
        if not (file.filename.endswith('.xlsx') or file.filename.endswith('.xls')):
            return jsonify({'success': False, 'message': '请选择Excel文件'})
        
        # 保存文件到临时位置
        filename = secure_filename(file.filename)
        temp_path = os.path.join('temp', filename)
        os.makedirs('temp', exist_ok=True)
        file.save(temp_path)
        
        # 使用现有的Excel导入功能
        success, message, results = excel_importer.import_from_excel(temp_path)
        
        # 解析结果
        materials = []
        for result in results:
            if result['success']:
                material = {
                    'barcode': '',
                    'qrcode': '',
                    'name': result.get('name', ''),
                    'nickname': '',
                    'category': '',
                    'machine': '',
                    'material': '',
                    'manufacturer': '',
                    'unit': '',
                    'specification': result.get('specification', ''),
                    'current_stock': 0,
                    'alert_stock': 0,
                    'shelf_number': '',
                    'row_number': '',
                    'grid_number': '',
                    'remark': result.get('message', '')
                }
                materials.append(material)
        
        # 删除临时文件
        os.remove(temp_path)
        
        if success:
            return jsonify({'success': True, 'materials': materials, 'message': message})
        else:
            return jsonify({'success': False, 'message': message})
    except Exception as e:
        print(f"Excel导入错误: {e}")
        return jsonify({'success': False, 'message': f'Excel文件解析失败: {str(e)}'})

@app.route('/api/get-inventory-logs', methods=['GET'])
def api_get_inventory_logs():
    logs = inventory_manager.get_inventory_logs()
    return jsonify(logs)

@app.route('/api/backup/statistics', methods=['GET'])
def api_backup_statistics():
    stats = db_backup.get_backup_statistics()
    return jsonify(stats)

@app.route('/api/backup/records', methods=['GET'])
def api_backup_records():
    records = db_backup.get_backup_records()
    return jsonify(records)

@app.route('/api/backup/perform', methods=['POST'])
def api_backup_perform():
    data = request.json
    backup_type = data.get('type', 'auto') if data else 'auto'
    export_excel = data.get('export_excel', True) if data else True
    success, message, _ = db_backup.perform_backup(backup_type if backup_type != 'auto' else None, export_excel)
    return jsonify({'success': success, 'message': message})

@app.route('/api/backup/delete', methods=['POST'])
def api_backup_delete():
    data = request.json
    filename = data.get('filename')
    success, message = db_backup.delete_backup(filename)
    return jsonify({'success': success, 'message': message})

@app.route('/api/backup/restore', methods=['POST'])
def api_backup_restore():
    data = request.json
    filename = data.get('filename')
    success, message = db_backup.restore_backup(filename)
    return jsonify({'success': success, 'message': message})

@app.route('/api/backup/cleanup', methods=['POST'])
def api_backup_cleanup():
    success, message, _ = db_backup.cleanup_old_backups()
    return jsonify({'success': success, 'message': message})

@app.route('/api/backup/config', methods=['GET'])
def api_backup_config_get():
    config = db_backup.get_backup_config()
    return jsonify(config)

@app.route('/api/backup/config', methods=['POST'])
def api_backup_config_post():
    data = request.json
    success, message = db_backup.update_backup_config(data)
    return jsonify({'success': success, 'message': message})

@app.route('/api/chat', methods=['POST'])
def chat():
    """处理用户聊天请求"""
    data = request.json
    user_input = data.get('message')
    session_id = data.get('session_id')
    if not user_input:
        return jsonify({'error': 'Missing message parameter'}), 400
    
    try:
        response, tool_calls, session_id = agent.process_request_with_details(user_input, session_id)
        return jsonify({
            'response': response,
            'tool_calls': tool_calls,
            'session_id': session_id
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/chat/sessions', methods=['GET'])
def get_sessions():
    """获取历史会话列表"""
    try:
        sessions = agent.get_sessions()
        return jsonify({'sessions': sessions})
    except Exception as e:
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

@app.route('/api/chat/stream', methods=['POST'])
def chat_stream():
    """流式处理用户聊天请求"""
    data = request.json
    user_input = data.get('message')
    session_id = data.get('session_id')
    if not user_input:
        return jsonify({'error': 'Missing message parameter'}), 400
    
    def generate():
        try:
            for chunk in agent.process_request_stream(user_input, session_id):
                yield chunk
        except Exception as e:
            yield json.dumps({"type": "error", "data": str(e)}) + "\n"
    
    return Response(generate(), mimetype='text/plain')

@app.route('/api/smart-inventory/chat', methods=['POST'])
def api_smart_inventory_chat():
    """智能出入库AI对话接口"""
    data = request.json
    message = data.get('message', '')
    
    try:
        result = smart_inventory.process_user_input(message)
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'type': 'chat', 'message': f'处理出错: {str(e)}', 'commands': []})

@app.route('/api/smart-inventory/execute', methods=['POST'])
def api_smart_inventory_execute():
    """执行智能出入库命令"""
    data = request.json
    commands = data.get('commands', [])
    
    try:
        results = smart_inventory.execute_commands(commands)
        return jsonify(results)
    except Exception as e:
        return jsonify([{'success': False, 'message': f'执行命令时出错: {str(e)}'}])

@app.route('/api/export-excel', methods=['GET'])
def api_export_excel():
    try:
        import pandas as pd
        import io
        import sqlite3
        from datetime import datetime
        
        # 连接数据库
        conn = sqlite3.connect('inventory.db')
        
        # 导出物料表
        materials_df = pd.read_sql_query('SELECT * FROM materials', conn)
        
        # 导出出入库记录表
        logs_df = pd.read_sql_query('SELECT * FROM inventory_logs', conn)
        
        # 创建 Excel 文件
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            materials_df.to_excel(writer, sheet_name='Materials', index=False)
            logs_df.to_excel(writer, sheet_name='Inventory Logs', index=False)
        
        conn.close()
        
        # 设置响应
        output.seek(0)
        from flask import send_file
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f'inventory_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 定时任务设置
def setup_scheduler():
    scheduler = BackgroundScheduler()
    
    config = db_backup.get_backup_config()
    
    scheduler.add_job(
        func=db_backup.perform_backup,
        trigger="cron",
        hour=config.get('backup_hour', 1),
        minute=config.get('backup_minute', 0),
        id="daily_backup",
        name="每日数据库备份"
    )
    
    scheduler.add_job(
        func=excel_exporter.export_to_excel,
        trigger="cron",
        hour=2,
        minute=0,
        id="daily_export",
        name="每日 Excel 导出"
    )
    
    scheduler.start()
    return scheduler

if __name__ == '__main__':
    # 启动定时任务调度器
    scheduler = setup_scheduler()
    
    try:
        app.run(debug=True, use_reloader=False)
    finally:
        # 关闭调度器
        scheduler.shutdown()
