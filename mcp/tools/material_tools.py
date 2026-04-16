import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from plugins.db import db

class MaterialTools:
    """物料管理工具"""
    
    @staticmethod
    def get_all_materials():
        """获取所有物料信息（简要）"""
        materials = db.get_all_materials()
        material_list = []
        for material in materials:
            material_list.append({
                "id": material[0],
                "barcode": material[1] or "",
                "name": material[3] or "",
                "current_stock": material[10],
                "alert_stock": material[11]
            })
        return material_list
    
    @staticmethod
    def get_material_by_id(material_id):
        """根据ID获取物料详细信息"""
        material = db.get_material_by_id(material_id)
        if material:
            return {
                "id": material[0],
                "barcode": material[1] or "",
                "qrcode": material[2] or "",
                "name": material[3] or "",
                "nickname": material[4] or "",
                "category": material[5] or "",
                "machine": material[6] or "",
                "material": material[7] or "",
                "unit": material[8] or "",
                "specification": material[9] or "",
                "current_stock": material[10],
                "alert_stock": material[11],
                "shelf_number": material[12] or "",
                "row_number": material[13] or "",
                "grid_number": material[14] or "",
                "remark": material[15] or ""
            }
        return None
    
    @staticmethod
    def get_material_by_barcode(barcode):
        """根据条码获取物料"""
        materials = db.get_all_materials()
        for material in materials:
            if material[1] == barcode:
                return {
                    "id": material[0],
                    "barcode": material[1] or "",
                    "qrcode": material[2] or "",
                    "name": material[3] or "",
                    "nickname": material[4] or "",
                    "category": material[5] or "",
                    "machine": material[6] or "",
                    "material": material[7] or "",
                    "unit": material[8] or "",
                    "specification": material[9] or "",
                    "current_stock": material[10],
                    "alert_stock": material[11],
                    "shelf_number": material[12] or "",
                    "row_number": material[13] or "",
                    "grid_number": material[14] or "",
                    "remark": material[15] or ""
                }
        return None
    
    @staticmethod
    def add_material(data):
        """添加物料"""
        success = db.add_material(data)
        return {"success": success}
    
    @staticmethod
    def update_material(material_id, data):
        """更新物料信息"""
        success = db.update_material(material_id, data)
        return {"success": success}
    
    @staticmethod
    def delete_material(material_id):
        """删除物料"""
        success = db.delete_material(material_id)
        return {"success": success}
    
    @staticmethod
    def get_categories():
        """获取所有物料类别"""
        materials = db.get_all_materials()
        categories = set()
        for material in materials:
            if material[5]:
                categories.add(material[5])
        return sorted(list(categories))
    
    @staticmethod
    def get_materials_by_category(category):
        """根据类别获取物料"""
        materials = db.get_all_materials()
        result = []
        for material in materials:
            if material[5] == category:
                result.append({
                    "id": material[0],
                    "name": material[3] or "",
                    "barcode": material[1] or "",
                    "current_stock": material[10],
                    "alert_stock": material[11],
                    "unit": material[8] or ""
                })
        return result
