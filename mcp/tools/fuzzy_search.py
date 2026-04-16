import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from plugins.db import db
import re
import difflib

class FuzzySearchTool:
    """模糊搜索工具"""
    
    @staticmethod
    def _calculate_similarity(str1, str2):
        """计算两个字符串的相似度"""
        if not str1 or not str2:
            return 0
        return difflib.SequenceMatcher(None, str1.lower(), str2.lower()).ratio()
    
    @staticmethod
    def _fuzzy_match(keyword, text):
        """模糊匹配检查"""
        if not keyword or not text:
            return False
        
        keyword = keyword.lower()
        text = text.lower()
        
        if keyword in text:
            return True
        
        words = keyword.split()
        for word in words:
            if word in text:
                return True
        
        if FuzzySearchTool._calculate_similarity(keyword, text) > 0.6:
            return True
        
        return False
    
    @staticmethod
    def search_materials(keyword, limit=20):
        """
        模糊搜索物料
        支持搜索：名称、昵称、条码、二维码、类别、机器、材质、规格、备注
        """
        all_materials = db.get_all_materials()
        matched_materials = []
        
        for material in all_materials:
            material_id = material[0]
            barcode = material[1] or ""
            qrcode = material[2] or ""
            name = material[3] or ""
            nickname = material[4] or ""
            category = material[5] or ""
            machine = material[6] or ""
            material_type = material[7] or ""
            specification = material[9] or ""
            remark = material[15] or ""
            current_stock = material[10]
            alert_stock = material[11]
            
            search_texts = [name, nickname, barcode, qrcode, category, machine, material_type, specification, remark]
            
            is_match = False
            best_similarity = 0
            
            for text in search_texts:
                if FuzzySearchTool._fuzzy_match(keyword, text):
                    is_match = True
                    similarity = FuzzySearchTool._calculate_similarity(keyword, text)
                    if similarity > best_similarity:
                        best_similarity = similarity
            
            if is_match:
                matched_materials.append({
                    "id": material_id,
                    "barcode": barcode,
                    "qrcode": qrcode,
                    "name": name,
                    "nickname": nickname,
                    "category": category,
                    "machine": machine,
                    "material": material_type,
                    "unit": material[8] or "",
                    "specification": specification,
                    "current_stock": current_stock,
                    "alert_stock": alert_stock,
                    "shelf_number": material[12] or "",
                    "row_number": material[13] or "",
                    "grid_number": material[14] or "",
                    "remark": remark,
                    "similarity": round(best_similarity, 2)
                })
        
        matched_materials.sort(key=lambda x: x["similarity"], reverse=True)
        return matched_materials[:limit]
    
    @staticmethod
    def search_inventory(keyword, limit=20):
        """
        模糊搜索库存信息
        返回匹配物料的库存详情
        """
        materials = FuzzySearchTool.search_materials(keyword, limit)
        
        results = []
        for mat in materials:
            results.append({
                "id": mat["id"],
                "name": mat["name"],
                "nickname": mat["nickname"],
                "barcode": mat["barcode"],
                "current_stock": mat["current_stock"],
                "alert_stock": mat["alert_stock"],
                "unit": mat["unit"],
                "category": mat["category"],
                "location": f"{mat['shelf_number']}架 {mat['row_number']}排 {mat['grid_number']}格".strip(),
                "is_low_stock": mat["current_stock"] <= mat["alert_stock"],
                "similarity": mat["similarity"]
            })
        
        return results
    
    @staticmethod
    def get_material_by_id(material_id):
        """根据ID获取物料详情"""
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
