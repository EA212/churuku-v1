import pandas as pd
from plugins.db import db
from plugins.inventory import inventory_manager
import datetime

# Excel 表头到数据库字段的映射
COLUMN_MAPPING = {
    # 物料基础信息
    '配件名称': 'name',
    '名称': 'name',
    '物料名称': 'name',
    
    '条形码': 'barcode',
    '条码': 'barcode',
    '物料编码': 'barcode',
    
    '二维码': 'qrcode',
    
    '别名': 'nickname',
    '简称': 'nickname',
    
    '类别': 'category',
    '分类': 'category',
    '物料类别': 'category',
    
    '设备名称': 'machine',
    '设备': 'machine',
    '所属设备': 'machine',
    
    '材质': 'material',
    '材料': 'material',
    
    '单位': 'unit',
    '计量单位': 'unit',
    
    '规格型号': 'specification',
    '规格': 'specification',
    '型号': 'specification',
    '规格/型号': 'specification',
    
    # 入库相关
    '数量': 'quantity',
    '入库数量': 'quantity',
    '数量 (入库)': 'quantity',
    
    '入库人员': 'operator',
    '操作人员': 'operator',
    '经办人': 'operator',
    '入库人': 'operator',
    
    '备注': 'remark',
    '备注说明': 'remark',
    '说明': 'remark',
    
    # 库存相关（可选）
    '当前库存': 'current_stock',
    '库存': 'current_stock',
    '现有库存': 'current_stock',
    
    '预警库存': 'alert_stock',
    '安全库存': 'alert_stock',
    '最低库存': 'alert_stock',
    
    # 货位相关
    '货架号': 'shelf_number',
    '货架': 'shelf_number',
    '货位': 'shelf_number',
    
    '排号': 'row_number',
    '排': 'row_number',
    
    '格号': 'grid_number',
    '格': 'grid_number',
    '货格': 'grid_number',
    
    # 其他
    '是否有图纸': 'has_drawing',
    '供应商信息': 'supplier_info',
    '供应商': 'supplier_info',
    '图片': 'image_info',
}

class ExcelImporter:
    def __init__(self):
        self.db = db
        self.inventory_manager = inventory_manager
    
    def import_from_excel(self, file_path):
        """从 Excel 文件批量导入入库数据"""
        try:
            # 读取 Excel 文件
            df = pd.read_excel(file_path)
            
            # 验证必要的列
            name_columns = ['配件名称', '名称', '物料名称']
            has_name_column = any(col in df.columns for col in name_columns)
            
            if not has_name_column:
                return False, "缺少必要的列：配件名称（或名称、物料名称）", []
            
            results = []
            
            # 逐行处理数据
            for index, row in df.iterrows():
                result = self._process_row(row, index + 1)
                results.append(result)
            
            # 统计结果
            success_count = sum(1 for r in results if r['success'])
            error_count = len(results) - success_count
            
            return True, f"导入完成，成功 {success_count} 条，失败 {error_count} 条", results
            
        except Exception as e:
            return False, f"导入失败：{str(e)}", []
    
    def _map_row_to_material(self, row):
        """将 Excel 行数据映射到物料字典"""
        material_data = {}
        
        for excel_col, db_field in COLUMN_MAPPING.items():
            if excel_col in row.index:
                value = row.get(excel_col)
                # 处理空值
                if pd.notna(value):
                    if isinstance(value, str):
                        value = value.strip()
                    if value:  # 非空才添加
                        material_data[db_field] = value
        
        return material_data
    
    def _process_row(self, row, row_number):
        """处理单行数据"""
        try:
            # 映射 Excel 数据到物料字段
            material_data = self._map_row_to_material(row)
            
            # 获取配件名称（必填）
            name = material_data.get('name', '').strip()
            if not name:
                return {
                    'success': False,
                    'name': str(row.get('配件名称', '')),
                    'specification': material_data.get('specification', ''),
                    'quantity': material_data.get('quantity', 0),
                    'message': f'第{row_number}行：配件名称不能为空',
                    'row': row_number
                }
            
            # 获取入库数量（必填）
            quantity = material_data.get('quantity', 0)
            try:
                quantity = int(float(quantity))
                if quantity <= 0:
                    return {
                        'success': False,
                        'name': name,
                        'specification': material_data.get('specification', ''),
                        'quantity': quantity,
                        'message': f'数量必须大于 0',
                        'row': row_number
                    }
            except (ValueError, TypeError):
                quantity = 1  # 默认值
            
            # 查找现有物料
            material = self._find_material(material_data)
            
            if material:
                # 物料存在，执行入库操作
                operator = material_data.get('operator', '系统导入')
                remark = material_data.get('remark', 'Excel 批量导入')
                
                result, message = self.inventory_manager.add_inventory(
                    material_id=material[0],
                    quantity=quantity,
                    operator=operator,
                    remark=remark
                )
                
                return {
                    'success': result,
                    'name': name,
                    'specification': material_data.get('specification', ''),
                    'quantity': quantity,
                    'message': message,
                    'row': row_number,
                    'action': '入库'
                }
            else:
                # 物料不存在，创建新物料
                return self._create_new_material(material_data, quantity, row_number)
            
        except Exception as e:
            return {
                'success': False,
                'name': str(row.get('配件名称', '')),
                'specification': str(row.get('规格型号', '')),
                'quantity': str(row.get('数量', '')),
                'message': f'处理失败：{str(e)}',
                'row': row_number
            }
    
    def _find_material(self, material_data):
        """根据物料数据查找现有物料"""
        materials = db.get_all_materials()
        
        name = material_data.get('name', '')
        specification = material_data.get('specification', '')
        barcode = material_data.get('barcode', '')
        
        for material in materials:
            # material[1]=barcode, material[3]=name, material[9]=specification
            match = False
            
            # 优先匹配条形码
            if barcode and material[1] == barcode:
                match = True
            # 其次匹配名称 + 规格
            elif material[3] == name:
                if specification:
                    if material[9] == specification:
                        match = True
                else:
                    match = True
            
            if match:
                return material
        
        return None
    
    def _create_new_material(self, material_data, quantity, row_number):
        """创建新物料并入库"""
        try:
            # 设置默认库存
            if 'current_stock' not in material_data:
                material_data['current_stock'] = 0
            if 'alert_stock' not in material_data:
                material_data['alert_stock'] = 0
            
            # 添加物料到数据库
            success = db.add_material(material_data)
            
            if not success:
                return {
                    'success': False,
                    'name': material_data.get('name', ''),
                    'specification': material_data.get('specification', ''),
                    'quantity': quantity,
                    'message': '创建物料失败',
                    'row': row_number,
                    'action': '创建'
                }
            
            # 获取新创建的物料 ID
            new_material = self._find_material(material_data)
            
            if not new_material:
                return {
                    'success': False,
                    'name': material_data.get('name', ''),
                    'specification': material_data.get('specification', ''),
                    'quantity': quantity,
                    'message': '创建物料后未找到记录',
                    'row': row_number,
                    'action': '创建'
                }
            
            # 执行入库操作
            operator = material_data.get('operator', '系统导入')
            remark = material_data.get('remark', 'Excel 批量导入 - 新物料')
            
            result, message = self.inventory_manager.add_inventory(
                material_id=new_material[0],
                quantity=quantity,
                operator=operator,
                remark=remark
            )
            
            return {
                'success': result,
                'name': material_data.get('name', ''),
                'specification': material_data.get('specification', ''),
                'quantity': quantity,
                'message': f"{'入库成功' if result else message}（新物料已创建）",
                'row': row_number,
                'action': '创建 + 入库'
            }
            
        except Exception as e:
            return {
                'success': False,
                'name': material_data.get('name', ''),
                'specification': material_data.get('specification', ''),
                'quantity': quantity,
                'message': f'创建物料失败：{str(e)}',
                'row': row_number,
                'action': '创建'
            }

# 全局导入器实例
excel_importer = ExcelImporter()
