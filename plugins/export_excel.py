import sqlite3
import os
import pandas as pd
from datetime import datetime

class ExcelExporter:
    def __init__(self, db_path='inventory.db', output_dir='recover'):
        self.db_path = db_path
        self.output_dir = output_dir
        self.excel_output_dir = os.path.join(output_dir, 'excel')
        os.makedirs(self.excel_output_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)
    
    def export_to_excel(self):
        try:
            # 连接数据库
            conn = sqlite3.connect(self.db_path)
            
            # 导出物料表
            materials_df = pd.read_sql_query('SELECT * FROM materials', conn)
            
            # 导出出入库记录表
            logs_df = pd.read_sql_query('SELECT * FROM inventory_logs', conn)
            
            # 生成文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = os.path.join(self.excel_output_dir, f'inventory_export_{timestamp}.xlsx')
            
            # 写入Excel文件
            with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                materials_df.to_excel(writer, sheet_name='Materials', index=False)
                logs_df.to_excel(writer, sheet_name='Inventory Logs', index=False)
            
            conn.close()
            return True, f'导出成功，文件保存至: {output_file}'
        except Exception as e:
            print(f"导出Excel时出错: {e}")
            return False, f'导出失败: {str(e)}'

# 全局实例
excel_exporter = ExcelExporter()