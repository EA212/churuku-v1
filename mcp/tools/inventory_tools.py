import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from plugins.inventory import inventory_manager
from plugins.db import db

class InventoryTools:
    """库存管理工具"""
    
    @staticmethod
    def add_inventory(material_id, quantity, operator, remark=""):
        """入库操作"""
        result, message = inventory_manager.add_inventory(material_id, quantity, operator, remark)
        return {"success": result, "message": message}
    
    @staticmethod
    def remove_inventory(material_id, quantity, operator, remark=""):
        """出库操作"""
        result, message = inventory_manager.remove_inventory(material_id, quantity, operator, remark)
        return {"success": result, "message": message}
    
    @staticmethod
    def get_inventory_status(material_id):
        """获取物料库存状态"""
        status = inventory_manager.get_inventory_status(material_id)
        return status
    
    @staticmethod
    def get_low_stock_materials():
        """获取库存预警物料列表"""
        all_materials = db.get_all_materials()
        low_stock = []
        
        for material in all_materials:
            current_stock = material[10]
            alert_stock = material[11]
            if current_stock <= alert_stock:
                low_stock.append({
                    "id": material[0],
                    "name": material[3] or "",
                    "barcode": material[1] or "",
                    "current_stock": current_stock,
                    "alert_stock": alert_stock,
                    "unit": material[8] or "",
                    "shortage": alert_stock - current_stock if current_stock < alert_stock else 0
                })
        
        return low_stock
    
    @staticmethod
    def get_all_materials_summary():
        """获取所有物料库存摘要"""
        all_materials = db.get_all_materials()
        summary = []
        
        for material in all_materials:
            summary.append({
                "id": material[0],
                "name": material[3] or "",
                "barcode": material[1] or "",
                "current_stock": material[10],
                "alert_stock": material[11],
                "unit": material[8] or "",
                "category": material[5] or "",
                "is_low_stock": material[10] <= material[11]
            })
        
        return summary
    
    @staticmethod
    def get_category_inventory(category=None):
        """按类别统计库存"""
        all_materials = db.get_all_materials()
        category_stats = {}
        
        for material in all_materials:
            mat_category = material[5] or "未分类"
            if category and mat_category != category:
                continue
            
            if mat_category not in category_stats:
                category_stats[mat_category] = {
                    "category": mat_category,
                    "material_count": 0,
                    "total_stock": 0,
                    "low_stock_count": 0
                }
            
            category_stats[mat_category]["material_count"] += 1
            category_stats[mat_category]["total_stock"] += material[10] or 0
            if material[10] <= material[11]:
                category_stats[mat_category]["low_stock_count"] += 1
        
        return list(category_stats.values())
