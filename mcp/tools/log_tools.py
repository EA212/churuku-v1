import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from plugins.inventory import inventory_manager
from plugins.db import db

class LogTools:
    """日志查询工具"""
    
    @staticmethod
    def get_inventory_logs(limit=100):
        """获取出入库记录"""
        logs = inventory_manager.get_inventory_logs(limit)
        return logs
    
    @staticmethod
    def search_logs(keyword=None, material_id=None, operator=None, log_type=None, start_date=None, end_date=None, limit=100):
        """
        高级搜索出入库记录
        支持多种筛选条件
        """
        all_logs = inventory_manager.get_inventory_logs(1000)
        filtered_logs = []
        
        for log in all_logs:
            match = True
            
            if keyword:
                keyword_lower = keyword.lower()
                if not (keyword_lower in str(log.get('material_name', '')).lower() or
                       keyword_lower in str(log.get('operator', '')).lower() or
                       keyword_lower in str(log.get('remark', '')).lower()):
                    match = False
            
            if material_id and log.get('material_id') != material_id:
                match = False
            
            if operator and operator not in str(log.get('operator', '')):
                match = False
            
            if log_type and log.get('type') != log_type:
                match = False
            
            if match:
                filtered_logs.append(log)
        
        return filtered_logs[:limit]
    
    @staticmethod
    def get_logs_by_material(material_id, limit=50):
        """获取指定物料的出入库记录"""
        return LogTools.search_logs(material_id=material_id, limit=limit)
    
    @staticmethod
    def get_logs_by_operator(operator, limit=50):
        """获取指定操作人的出入库记录"""
        return LogTools.search_logs(operator=operator, limit=limit)
    
    @staticmethod
    def get_in_logs(limit=50):
        """获取入库记录"""
        return LogTools.search_logs(log_type='in', limit=limit)
    
    @staticmethod
    def get_out_logs(limit=50):
        """获取出库记录"""
        return LogTools.search_logs(log_type='out', limit=limit)
    
    @staticmethod
    def get_statistics(days=30):
        """获取统计信息"""
        all_logs = inventory_manager.get_inventory_logs(10000)
        
        total_in = 0
        total_out = 0
        in_count = 0
        out_count = 0
        
        for log in all_logs:
            if log.get('type') == 'in':
                total_in += log.get('quantity', 0)
                in_count += 1
            elif log.get('type') == 'out':
                total_out += log.get('quantity', 0)
                out_count += 1
        
        return {
            "total_in_quantity": total_in,
            "total_out_quantity": total_out,
            "in_count": in_count,
            "out_count": out_count,
            "net_change": total_in - total_out
        }
