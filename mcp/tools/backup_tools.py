import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from plugins.backup import db_backup
from plugins.export_excel import excel_exporter

class BackupTools:
    """备份和导出工具"""
    
    @staticmethod
    def backup_database(backup_type=None, export_excel=True):
        """备份数据库"""
        success, message, filename = db_backup.perform_backup(backup_type, export_excel)
        return {
            "success": success,
            "message": message,
            "filename": filename
        }
    
    @staticmethod
    def export_excel():
        """导出Excel"""
        result, message = excel_exporter.export_to_excel()
        return {
            "success": result,
            "message": message
        }
    
    @staticmethod
    def get_backup_statistics():
        """获取备份统计信息"""
        stats = db_backup.get_backup_statistics()
        return stats
    
    @staticmethod
    def get_backup_records():
        """获取备份记录列表"""
        records = db_backup.get_backup_records()
        return records
    
    @staticmethod
    def delete_backup(filename):
        """删除备份"""
        success, message = db_backup.delete_backup(filename)
        return {
            "success": success,
            "message": message
        }
    
    @staticmethod
    def restore_backup(filename):
        """恢复备份"""
        success, message = db_backup.restore_backup(filename)
        return {
            "success": success,
            "message": message
        }
    
    @staticmethod
    def cleanup_old_backups():
        """清理旧备份"""
        success, message, deleted_count = db_backup.cleanup_old_backups()
        return {
            "success": success,
            "message": message,
            "deleted_count": deleted_count
        }
