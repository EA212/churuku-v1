from plugins.db import db
import datetime

class InventoryManager:
    def __init__(self):
        self.db = db
    
    def add_inventory(self, material_id, quantity, operator, remark):
        """入库操作"""
        try:
            # 更新库存
            success = self.db.update_stock(material_id, quantity, 'in')
            if not success:
                return False, "更新库存失败"
            
            # 记录入库日志
            datetime_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            log_success = self.db.add_inventory_log(material_id, 'in', quantity, datetime_str, operator, remark)
            if not log_success:
                return False, "记录入库日志失败"
            
            return True, "入库成功"
        except Exception as e:
            return False, f"入库操作失败: {str(e)}"
    
    def remove_inventory(self, material_id, quantity, operator, remark):
        """出库操作"""
        try:
            # 检查库存是否足够
            material = self.db.get_material_by_id(material_id)
            if not material:
                return False, "物料不存在"
            
            if material[11] < quantity:  # current_stock is at index 11
                return False, "库存不足"
            
            # 更新库存
            success = self.db.update_stock(material_id, quantity, 'out')
            if not success:
                return False, "更新库存失败"
            
            # 记录出库日志
            datetime_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            log_success = self.db.add_inventory_log(material_id, 'out', quantity, datetime_str, operator, remark)
            if not log_success:
                return False, "记录出库日志失败"
            
            return True, "出库成功"
        except Exception as e:
            return False, f"出库操作失败: {str(e)}"
    
    def get_inventory_status(self, material_id):
        """获取物料库存状态"""
        material = self.db.get_material_by_id(material_id)
        if not material:
            return None
        
        return {
            'id': material[0],
            'name': material[3],
            'current_stock': material[11],
            'alert_stock': material[12],
            'is_alert': material[11] <= material[12]
        }
    
    def get_all_inventory_status(self):
        """获取所有物料库存状态"""
        materials = self.db.get_all_materials()
        status_list = []
        
        for material in materials:
            status_list.append({
                'id': material[0],
                'barcode': material[1],
                'name': material[3],
                'current_stock': material[11],
                'alert_stock': material[12],
                'is_alert': material[11] <= material[12]
            })
        
        return status_list
    
    def get_inventory_logs(self, limit=100):
        """获取出入库记录"""
        logs = self.db.get_inventory_logs(limit)
        log_list = []
        
        for log in logs:
            material = self.db.get_material_by_id(log[1])
            material_name = material[3] if material else "未知物料"
            
            log_list.append({
                'id': log[0],
                'material_id': log[1],
                'material_name': material_name,
                'type': log[2],
                'quantity': log[3],
                'datetime': log[4],
                'operator': log[5],
                'remark': log[6]
            })
        
        return log_list

# 全局库存管理器实例
inventory_manager = InventoryManager()
