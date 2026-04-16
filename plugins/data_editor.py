from plugins.db import db

class DataEditor:
    def __init__(self):
        self.db = db
    
    def get_all_materials_full(self):
        materials = self.db.get_all_materials()
        materials_list = []
        for material in materials:
            materials_list.append({
                'id': material[0],
                'barcode': material[1],
                'qrcode': material[2],
                'name': material[3],
                'nickname': material[4],
                'category': material[5],
                'machine': material[6],
                'material': material[7],
                'manufacturer': material[8] if len(material) > 8 else None,
                'unit': material[9] if len(material) > 9 else material[8],
                'specification': material[10] if len(material) > 10 else material[9],
                'current_stock': material[11] if len(material) > 11 else material[10],
                'alert_stock': material[12] if len(material) > 12 else material[11],
                'shelf_number': material[13] if len(material) > 13 else material[12],
                'row_number': material[14] if len(material) > 14 else material[13],
                'grid_number': material[15] if len(material) > 15 else material[14],
                'remark': material[16] if len(material) > 16 else material[15]
            })
        return materials_list
    
    def update_material_field(self, material_id, field, value):
        try:
            data = {field: value}
            result = self.db.update_material(material_id, data)
            if result:
                return True, f'成功更新字段 {field}'
            else:
                return False, '更新失败'
        except Exception as e:
            return False, f'更新时出错：{str(e)}'
    
    def update_material_multiple_fields(self, material_id, data):
        try:
            result = self.db.update_material(material_id, data)
            if result:
                return True, '成功更新所有字段'
            else:
                return False, '更新失败'
        except Exception as e:
            return False, f'更新时出错：{str(e)}'

data_editor = DataEditor()
