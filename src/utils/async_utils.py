#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
异步工具类
处理异步资源管理和Windows asyncio问题
"""

import asyncio
import logging
import sys
import gc
from typing import Any, Callable, Optional
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)

class AsyncResourceManager:
    """异步资源管理器"""
    
    def __init__(self):
        self.resources = []
        self.cleanup_callbacks = []
    
    def register_resource(self, resource: Any, cleanup_func: Optional[Callable] = None):
        """注册资源"""
        self.resources.append(resource)
        if cleanup_func:
            self.cleanup_callbacks.append(cleanup_func)
    
    async def cleanup_all(self):
        """清理所有资源"""
        for callback in self.cleanup_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()
            except Exception as e:
                logger.warning(f"清理资源时出错: {e}")
        
        # 强制垃圾回收
        gc.collect()
    
    def __del__(self):
        """析构函数"""
        try:
            # 尝试清理资源
            if self.resources:
                for resource in self.resources:
                    if hasattr(resource, 'close'):
                        try:
                            resource.close()
                        except:
                            pass
        except:
            pass

def safe_run_async(coro, *args, **kwargs):
    """安全运行异步函数"""
    try:
        # 检查是否已有事件循环
        try:
            loop = asyncio.get_running_loop()
            if loop.is_running():
                # 如果已有运行中的循环，创建新任务
                return asyncio.create_task(coro)
            else:
                # 如果循环未运行，直接运行
                return loop.run_until_complete(coro)
        except RuntimeError:
            # 没有事件循环，创建新的
            return asyncio.run(coro)
    except Exception as e:
        logger.error(f"运行异步函数失败: {e}")
        raise

@asynccontextmanager
async def async_resource_manager():
    """异步资源管理器上下文"""
    manager = AsyncResourceManager()
    try:
        yield manager
    finally:
        await manager.cleanup_all()

def cleanup_async_resources():
    """清理异步资源"""
    try:
        # 获取当前事件循环
        loop = asyncio.get_event_loop()
        if not loop.is_closed():
            # 取消所有待处理的任务
            pending = asyncio.all_tasks(loop)
            for task in pending:
                if not task.done():
                    task.cancel()
            
            # 运行清理
            loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
    except Exception as e:
        logger.warning(f"清理异步资源时出错: {e}")
    finally:
        # 强制垃圾回收
        gc.collect()

def safe_main(async_func):
    """安全的主函数装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return asyncio.run(async_func(*args, **kwargs))
        except KeyboardInterrupt:
            print("\n程序被用户中断")
        except Exception as e:
            print(f"程序运行出错: {e}")
            logger.error(f"程序运行出错: {e}")
        finally:
            cleanup_async_resources()
    
    return wrapper

class WindowsAsyncFix:
    """Windows异步修复类"""
    
    @staticmethod
    def setup_event_loop():
        """设置事件循环"""
        if sys.platform == "win32":
            # Windows特定设置
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    @staticmethod
    def cleanup_event_loop():
        """清理事件循环"""
        try:
            loop = asyncio.get_event_loop()
            if not loop.is_closed():
                # 取消所有任务
                pending = asyncio.all_tasks(loop)
                for task in pending:
                    if not task.done():
                        task.cancel()
                
                # 等待所有任务完成
                if pending:
                    loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
        except Exception as e:
            logger.warning(f"清理事件循环时出错: {e}")
        finally:
            # 强制垃圾回收
            gc.collect()

def run_with_cleanup(async_func, *args, **kwargs):
    """带清理的异步函数运行"""
    # 设置Windows事件循环
    WindowsAsyncFix.setup_event_loop()
    
    try:
        return asyncio.run(async_func(*args, **kwargs))
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"程序运行出错: {e}")
        logger.error(f"程序运行出错: {e}")
    finally:
        # 清理资源
        WindowsAsyncFix.cleanup_event_loop()
        cleanup_async_resources()


