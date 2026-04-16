import sqlite3
import os
import shutil
from datetime import datetime, date
import json

class DatabaseBackup:
    def __init__(self, db_path='inventory.db', backup_dir='recover'):
        self.db_path = db_path
        self.backup_dir = backup_dir
        self.db_backup_dir = os.path.join(backup_dir, 'db')
        self.excel_backup_dir = os.path.join(backup_dir, 'excel')
        os.makedirs(self.db_backup_dir, exist_ok=True)
        os.makedirs(self.excel_backup_dir, exist_ok=True)
        os.makedirs(self.backup_dir, exist_ok=True)
        self.last_backup_date = None
        self.incremental_log_file = os.path.join(backup_dir, 'incremental_log.json')
        self.backup_config_file = os.path.join(backup_dir, 'backup_config.json')
        self.load_last_backup_info()
        self.load_backup_config()
    
    def load_last_backup_info(self):
        if os.path.exists(self.incremental_log_file):
            try:
                with open(self.incremental_log_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.last_backup_date = data.get('last_backup_date')
            except Exception as e:
                print(f"加载备份记录失败：{e}")
    
    def save_last_backup_info(self):
        data = {
            'last_backup_date': str(date.today()),
            'last_backup_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        try:
            with open(self.incremental_log_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存备份记录失败：{e}")
    
    def load_backup_config(self):
        if os.path.exists(self.backup_config_file):
            try:
                with open(self.backup_config_file, 'r', encoding='utf-8') as f:
                    self.config = json.load(f)
            except Exception as e:
                print(f"加载备份配置失败：{e}")
                self.config = self.get_default_config()
        else:
            self.config = self.get_default_config()
            self.save_backup_config()
    
    def get_default_config(self):
        return {
            'auto_backup_enabled': True,
            'backup_hour': 1,
            'backup_minute': 0,
            'backup_frequency': 'daily',
            'retention_days': 30,
            'backup_type': 'incremental',
            'export_excel': True
        }
    
    def save_backup_config(self):
        try:
            with open(self.backup_config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
            return True, '配置保存成功'
        except Exception as e:
            return False, f'保存配置失败：{str(e)}'
    
    def update_backup_config(self, new_config):
        self.config.update(new_config)
        return self.save_backup_config()
    
    def get_backup_config(self):
        return self.config
    
    def perform_backup(self, backup_type=None, export_excel=False):
        try:
            if backup_type is None:
                backup_type = self.config.get('backup_type', 'incremental')
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            today = date.today()
            messages = []
            
            # 数据库备份
            if backup_type == 'full' or self.last_backup_date != str(today):
                backup_path = os.path.join(self.db_backup_dir, f'full_backup_{today}.db')
                shutil.copy2(self.db_path, backup_path)
                self.last_backup_date = str(today)
                self.save_last_backup_info()
                backup_info = {
                    'type': 'full',
                    'path': backup_path,
                    'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'size': os.path.getsize(backup_path)
                }
                messages.append('全量备份成功')
            else:
                backup_path = os.path.join(self.db_backup_dir, f'incremental_backup_{timestamp}.db')
                shutil.copy2(self.db_path, backup_path)
                backup_info = {
                    'type': 'incremental',
                    'path': backup_path,
                    'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'size': os.path.getsize(backup_path)
                }
                messages.append('增量备份成功')
            
            # Excel 备份
            if export_excel:
                try:
                    import pandas as pd
                    conn = sqlite3.connect(self.db_path)
                    
                    materials_df = pd.read_sql_query('SELECT * FROM materials', conn)
                    logs_df = pd.read_sql_query('SELECT * FROM inventory_logs', conn)
                    
                    excel_path = os.path.join(self.excel_backup_dir, f'backup_{timestamp}.xlsx')
                    
                    with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
                        materials_df.to_excel(writer, sheet_name='Materials', index=False)
                        logs_df.to_excel(writer, sheet_name='Inventory Logs', index=False)
                    
                    conn.close()
                    messages.append('Excel 导出成功')
                    backup_info['excel_path'] = excel_path
                except Exception as e:
                    print(f"导出 Excel 失败：{e}")
                    messages.append(f'Excel 导出失败：{str(e)}')
            
            return True, '，'.join(messages), backup_info
        except Exception as e:
            print(f"备份数据库时出错：{e}")
            return False, f'备份失败：{str(e)}', None
    
    def get_backup_records(self):
        try:
            records = []
            if os.path.exists(self.db_backup_dir):
                files = os.listdir(self.db_backup_dir)
                for file in sorted(files, reverse=True):
                    if file.endswith('.db'):
                        file_path = os.path.join(self.db_backup_dir, file)
                        stat_info = os.stat(file_path)
                        
                        backup_type = '全量' if 'full' in file else '增量'
                        
                        records.append({
                            'filename': file,
                            'path': file_path,
                            'type': backup_type,
                            'size': stat_info.st_size,
                            'size_mb': round(stat_info.st_size / 1024 / 1024, 2),
                            'create_time': datetime.fromtimestamp(stat_info.st_ctime).strftime('%Y-%m-%d %H:%M:%S'),
                            'modify_time': datetime.fromtimestamp(stat_info.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                        })
            return records
        except Exception as e:
            print(f"获取备份记录失败：{e}")
            return []
    
    def delete_backup(self, filename):
        try:
            file_path = os.path.join(self.db_backup_dir, filename)
            if os.path.exists(file_path):
                os.remove(file_path)
                return True, '删除成功'
            else:
                return False, '文件不存在'
        except Exception as e:
            return False, f'删除失败：{str(e)}'
    
    def restore_backup(self, filename):
        try:
            file_path = os.path.join(self.db_backup_dir, filename)
            if not os.path.exists(file_path):
                return False, '备份文件不存在'
            
            backup_file = os.path.join(self.db_backup_dir, f'restore_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db')
            shutil.copy2(self.db_path, backup_file)
            
            shutil.copy2(file_path, self.db_path)
            return True, f'恢复成功，原数据库已备份至：{backup_file}'
        except Exception as e:
            return False, f'恢复失败：{str(e)}'
    
    def cleanup_old_backups(self, retention_days=None):
        if retention_days is None:
            retention_days = self.config.get('retention_days', 30)
        
        try:
            cutoff_date = datetime.now().timestamp() - (retention_days * 24 * 60 * 60)
            deleted_count = 0
            
            if os.path.exists(self.db_backup_dir):
                for file in os.listdir(self.db_backup_dir):
                    if file.endswith('.db') and 'restore_backup' not in file:
                        file_path = os.path.join(self.db_backup_dir, file)
                        if os.stat(file_path).st_mtime < cutoff_date:
                            os.remove(file_path)
                            deleted_count += 1
            
            return True, f'清理完成，删除了 {deleted_count} 个过期备份', deleted_count
        except Exception as e:
            return False, f'清理失败：{str(e)}', 0
    
    def get_backup_statistics(self):
        try:
            records = self.get_backup_records()
            total_size = sum(r['size'] for r in records)
            full_count = sum(1 for r in records if r['type'] == '全量')
            incremental_count = sum(1 for r in records if r['type'] == '增量')
            
            return {
                'total_backups': len(records),
                'full_backups': full_count,
                'incremental_backups': incremental_count,
                'total_size_mb': round(total_size / 1024 / 1024, 2),
                'last_backup': records[0]['create_time'] if records else '无备份记录',
                'retention_days': self.config.get('retention_days', 30)
            }
        except Exception as e:
            print(f"获取备份统计失败：{e}")
            return {
                'total_backups': 0,
                'full_backups': 0,
                'incremental_backups': 0,
                'total_size_mb': 0,
                'last_backup': '无备份记录',
                'retention_days': 30
            }

db_backup = DatabaseBackup()
