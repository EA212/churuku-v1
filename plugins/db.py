import sqlite3
import os
import threading

class Database:
    def __init__(self, db_path='inventory.db'):
        self.db_path = db_path
        self.local = threading.local()
        self.create_tables()
    
    def connect(self):
        if not hasattr(self.local, 'conn'):
            self.local.conn = sqlite3.connect(self.db_path)
            self.local.cursor = self.local.conn.cursor()
        return self.local.conn, self.local.cursor
    
    def create_tables(self):
        conn, cursor = self.connect()
        # 创建物料表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            barcode TEXT UNIQUE,
            qrcode TEXT,
            name TEXT NOT NULL,
            nickname TEXT,
            category TEXT,
            machine TEXT,
            material TEXT,
            manufacturer TEXT,
            unit TEXT,
            specification TEXT,
            current_stock INTEGER DEFAULT 0,
            alert_stock INTEGER DEFAULT 0,
            shelf_number TEXT,
            row_number TEXT,
            grid_number TEXT,
            remark TEXT
        )
        ''')
        
        # 为现有表添加 manufacturer 字段（如果不存在）
        try:
            cursor.execute('ALTER TABLE materials ADD COLUMN manufacturer TEXT')
        except sqlite3.OperationalError:
            # 字段已存在，忽略错误
            pass
        
        # 创建出入库记录表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS inventory_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            material_id INTEGER,
            type TEXT NOT NULL,  -- in: 入库, out: 出库
            quantity INTEGER NOT NULL,
            datetime TEXT NOT NULL,
            operator TEXT,
            remark TEXT,
            FOREIGN KEY (material_id) REFERENCES materials (id)
        )
        ''')
        
        conn.commit()
    
    def close(self):
        if hasattr(self.local, 'conn'):
            self.local.conn.close()
            delattr(self.local, 'conn')
            delattr(self.local, 'cursor')
    
    # 物料相关操作
    def add_material(self, data):
        try:
            conn, cursor = self.connect()
            cursor.execute('''
            INSERT INTO materials (barcode, qrcode, name, nickname, category, machine, material, manufacturer, unit, specification, current_stock, alert_stock, shelf_number, row_number, grid_number, remark)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                data.get('barcode'),
                data.get('qrcode'),
                data.get('name'),
                data.get('nickname'),
                data.get('category'),
                data.get('machine'),
                data.get('material'),
                data.get('manufacturer'),
                data.get('unit'),
                data.get('specification'),
                data.get('current_stock', 0),
                data.get('alert_stock', 0),
                data.get('shelf_number'),
                data.get('row_number'),
                data.get('grid_number'),
                data.get('remark')
            ))
            conn.commit()
            return True
        except Exception as e:
            print(f"Error adding material: {e}")
            return False
    
    def get_material_by_id(self, material_id):
        conn, cursor = self.connect()
        cursor.execute('SELECT * FROM materials WHERE id = ?', (material_id,))
        return cursor.fetchone()
    
    def get_material_by_barcode(self, barcode):
        conn, cursor = self.connect()
        cursor.execute('SELECT * FROM materials WHERE barcode = ?', (barcode,))
        return cursor.fetchone()
    
    def get_all_materials(self):
        conn, cursor = self.connect()
        cursor.execute('SELECT * FROM materials')
        return cursor.fetchall()
    
    def update_material(self, material_id, data):
        try:
            conn, cursor = self.connect()
            update_fields = []
            update_values = []
            
            for key, value in data.items():
                if key != 'id':
                    update_fields.append(f"{key} = ?")
                    update_values.append(value)
            
            update_values.append(material_id)
            
            cursor.execute(f'''
            UPDATE materials
            SET {', '.join(update_fields)}
            WHERE id = ?
            ''', update_values)
            
            conn.commit()
            return True
        except Exception as e:
            print(f"Error updating material: {e}")
            return False
    
    def delete_material(self, material_id):
        try:
            conn, cursor = self.connect()
            cursor.execute('DELETE FROM materials WHERE id = ?', (material_id,))
            conn.commit()
            return True
        except Exception as e:
            print(f"Error deleting material: {e}")
            return False
    
    def batch_add_materials(self, materials):
        try:
            conn, cursor = self.connect()
            success_count = 0
            failed_count = 0
            
            for material in materials:
                try:
                    cursor.execute('''
                    INSERT INTO materials (barcode, qrcode, name, nickname, category, machine, material, manufacturer, unit, specification, current_stock, alert_stock, shelf_number, row_number, grid_number, remark)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        material.get('barcode', ''),
                        material.get('qrcode', ''),
                        material.get('name', ''),
                        material.get('nickname', ''),
                        material.get('category', ''),
                        material.get('machine', ''),
                        material.get('material', ''),
                        material.get('manufacturer', ''),
                        material.get('unit', ''),
                        material.get('specification', ''),
                        material.get('current_stock', 0),
                        material.get('alert_stock', 0),
                        material.get('shelf_number', ''),
                        material.get('row_number', ''),
                        material.get('grid_number', ''),
                        material.get('remark', '')
                    ))
                    success_count += 1
                except Exception as e:
                    print(f"Error adding material {material.get('barcode')}: {e}")
                    failed_count += 1
            
            conn.commit()
            return True, success_count, failed_count
        except Exception as e:
            print(f"Error in batch add: {e}")
            return False, 0, len(materials)
    
    # 库存操作
    def update_stock(self, material_id, quantity, operation):
        try:
            material = self.get_material_by_id(material_id)
            if not material:
                return False
            
            current_stock = material[11]  # current_stock is at index 11
            
            if operation == 'in':
                new_stock = current_stock + quantity
            elif operation == 'out':
                if current_stock < quantity:
                    return False  # 库存不足
                new_stock = current_stock - quantity
            else:
                return False
            
            self.update_material(material_id, {'current_stock': new_stock})
            return True
        except Exception as e:
            print(f"Error updating stock: {e}")
            return False
    
    # 出入库记录
    def add_inventory_log(self, material_id, type_, quantity, datetime, operator, remark):
        try:
            conn, cursor = self.connect()
            cursor.execute('''
            INSERT INTO inventory_logs (material_id, type, quantity, datetime, operator, remark)
            VALUES (?, ?, ?, ?, ?, ?)
            ''', (material_id, type_, quantity, datetime, operator, remark))
            conn.commit()
            return True
        except Exception as e:
            print(f"Error adding inventory log: {e}")
            return False
    
    def get_inventory_logs(self, limit=100):
        conn, cursor = self.connect()
        cursor.execute('SELECT * FROM inventory_logs ORDER BY datetime DESC LIMIT ?', (limit,))
        return cursor.fetchall()

# 全局数据库实例
db = Database()
