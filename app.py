from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
from flask_cors import CORS
import json
import threading
import time
import os
import numpy as np
from datetime import datetime
from pathlib import Path
import shutil
from environment import CliffWalkingEnv
from algorithms import QLearningAgent, SarsaAgent

app = Flask(__name__)
app.config['SECRET_KEY'] = 'cliff-walking-secret-key'
CORS(app)
# 使用threading模式，确保后台线程可以发送事件
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading', logger=True, engineio_logger=True)

class DataSerializer:
    """数据序列化工具类"""
    
    @staticmethod
    def serialize_data(data):
        """安全序列化数据，处理numpy数组和元组键"""
        if isinstance(data, dict):
            return {str(k): DataSerializer.serialize_data(v) for k, v in data.items()}
        elif isinstance(data, (list, tuple)):
            return [DataSerializer.serialize_data(item) for item in data]
        elif isinstance(data, np.ndarray):
            return data.tolist()
        elif isinstance(data, np.integer):
            return int(data)
        elif isinstance(data, np.floating):
            return float(data)
        elif isinstance(data, np.bool_):
            return bool(data)
        else:
            return data

# 历史记录功能已删除，简化系统

class TrainingState:
    """训练状态枚举"""
    IDLE = "idle"
    TRAINING = "training"
    PAUSED = "paused"
    COMPLETED = "completed"
    ERROR = "error"

class TrainingService:
    def __init__(self):
        self.env = CliffWalkingEnv()
        self.agents = {
            'qlearning': QLearningAgent(self.env),
            'sarsa': SarsaAgent(self.env)
        }
        self.current_agent = None
        self.state = TrainingState.IDLE
        self.training_data = []
        self.training_thread = None
        self.stop_flag = False
        self.training_start_time = None
        
    def start_training(self, algorithm, parameters):
        """开始训练"""
        if self.state == TrainingState.TRAINING:
            return {"success": False, "message": "训练已在进行中"}
        
        # 历史记录功能已删除
        
        self.state = TrainingState.TRAINING
        self.current_agent = self.agents[algorithm]
        self.stop_flag = False
        self.training_start_time = datetime.now()
        
        # 更新参数
        self.current_agent.alpha = parameters['learningRate']
        self.current_agent.gamma = parameters['discountFactor']
        self.current_agent.epsilon = parameters['epsilon']
        
        # 清空之前的数据
        self.current_agent.episode_rewards = []
        self.current_agent.episode_steps = []
        self.current_agent.episode_paths = []
        self.training_data = []
        
        # 启动训练线程
        self.training_thread = threading.Thread(
            target=self._train_episodes,
            args=(parameters['episodes'],)
        )
        self.training_thread.start()
        
        return {"success": True, "message": "训练已开始"}
    
    def _train_episodes(self, episodes):
        """训练指定回合数"""
        try:
            for episode in range(episodes):
                if self.stop_flag or self.state != TrainingState.TRAINING:
                    break
                    
                # 执行一个回合
                episode_data = self.current_agent.train_episode()
                
                # 准备发送的数据 - 确保可序列化
                data = {
                    'episode': episode + 1,
                    'total_episodes': episodes,
                    'total_reward': float(episode_data['total_reward']),
                    'steps': int(episode_data['steps']),
                    'success': bool(episode_data['success']),
                    'path': DataSerializer.serialize_data(episode_data['path']),
                    'current_position': DataSerializer.serialize_data(episode_data['path'][-1]),
                    'statistics': DataSerializer.serialize_data(self.current_agent.get_statistics())
                }
                
                self.training_data.append(data)
                
                # 发送实时数据到前端（在应用上下文中发送，确保后台线程能正常工作）
                # 使用threading模式时，socketio.emit() 需要确保在正确的上下文中
                try:
                    # 输出调试信息
                    if (episode + 1) % 10 == 0 or episode == 0:
                        print(f"[后端调试] 准备发送回合 {episode + 1} 的数据")
                        print(f"[后端调试] 数据内容: episode={data['episode']}, reward={data['total_reward']:.2f}")
                    
                    # 在threading模式下，可以直接调用emit，但使用app_context更安全
                    socketio.emit('episode_update', data, namespace='/')
                    
                    if (episode + 1) % 10 == 0 or episode == 0:
                        print(f"[后端调试] 已调用 socketio.emit('episode_update')")
                    # 每10个回合也输出到控制台确认
                    if (episode + 1) % 10 == 0:
                        print(f"[后端] 已发送回合 {episode + 1} 的数据到前端，奖励: {data['total_reward']:.2f}")
                except Exception as e:
                    print(f"[后端错误] 发送数据失败: {e}")
                    import traceback
                    traceback.print_exc()
                
                # 每10个回合输出一次进度
                if (episode + 1) % 10 == 0:
                    print(f"训练进度: {episode + 1}/{episodes} 回合")
                
                # 控制更新频率
                time.sleep(0.1)
            
            # 训练完成
            self.state = TrainingState.COMPLETED
            
            # 获取统计信息
            stats = self.current_agent.get_statistics()
            print(f"\n[后端调试] 原始统计信息: {stats}")
            
            # 序列化数据
            serialized_stats = DataSerializer.serialize_data(stats)
            print(f"[后端调试] 序列化后的统计信息: {serialized_stats}")
            
            # 发送训练完成信号
            final_data = {
                'type': 'training_complete',
                'final_statistics': serialized_stats,
                'total_episodes': len(self.training_data)
            }
            print(f"[后端调试] 准备发送的完整数据: {final_data}")
            print(f"[后端调试] final_statistics类型: {type(final_data['final_statistics'])}")
            print(f"[后端调试] final_statistics键: {final_data['final_statistics'].keys() if isinstance(final_data['final_statistics'], dict) else 'N/A'}")
            
            print("=" * 60)
            print("[后端调试] ========== 发送训练完成事件 ==========")
            print(f"[后端调试] 完整数据对象: {final_data}")
            print(f"[后端调试] final_statistics内容:")
            for key, value in final_data['final_statistics'].items():
                print(f"  - {key}: {value} (类型: {type(value)})")
            print("=" * 60)
            
            with app.app_context():
                socketio.emit('training_complete', final_data, namespace='/')
            print("[后端调试] ✅ training_complete事件已发送到WebSocket")
            print("训练完成，结果已保存")
            
            # 在PowerShell中输出结果
            self._print_results()
            
        except Exception as e:
            self.state = TrainingState.ERROR
            print(f"训练过程中出现错误: {e}")
            with app.app_context():
                socketio.emit('training_error', {'message': str(e)}, namespace='/')
    
# 历史记录保存功能已删除
    
    def pause_training(self):
        """暂停训练"""
        if self.state == TrainingState.TRAINING:
            self.state = TrainingState.PAUSED
            self.stop_flag = True
            return {"success": True, "message": "训练已暂停"}
        return {"success": False, "message": "没有正在进行的训练"}
    
    def reset_training(self):
        """重置训练"""
        self.state = TrainingState.IDLE
        self.stop_flag = True
        if self.training_thread and self.training_thread.is_alive():
            self.training_thread.join()
        
        # 重置所有智能体
        for agent in self.agents.values():
            agent.episode_rewards = []
            agent.episode_steps = []
            agent.episode_paths = []
            agent.q_table = {}
        
        self.training_data = []
        self.current_agent = None
        return {"success": True, "message": "训练已重置"}
    
    def get_current_status(self):
        """获取当前状态"""
        if not self.current_agent:
            return None
        
        return {
            'is_training': self.is_training,
            'current_episode': len(self.current_agent.episode_rewards),
            'statistics': self.current_agent.get_statistics(),
            'training_data': self.training_data[-10:] if self.training_data else []
        }
    
    def _print_results(self):
        """在PowerShell中打印结果"""
        if not self.current_agent:
            return
        
        stats = self.current_agent.get_statistics()
        print("\n" + "="*50)
        print("实验完成 - 结果统计")
        print("="*50)
        print(f"算法: {type(self.current_agent).__name__}")
        print(f"总回合数: {stats.get('total_episodes', 0)}")
        print(f"平均奖励: {stats.get('average_reward', 0):.2f}")
        print(f"平均步数: {stats.get('average_steps', 0):.2f}")
        print(f"成功率: {stats.get('success_rate', 0)*100:.1f}%")
        print(f"收敛回合: {stats.get('convergence_episode', 0)}")
        print("="*50)

    def _print_policy_path(self, policy):
        """打印策略路径"""
        # 简化路径输出，避免过多重复信息
        current = self.env.start_state
        path = [current]
        actions = []
        
        while current != self.env.goal_state and len(path) < 20:  # 限制路径长度
            if current in policy:
                action = policy[current]
                actions.append(action)
                
                # 计算下一个状态
                dx, dy = self.env.action_effects[action]
                next_row = max(0, min(self.env.height - 1, current[0] + dx))
                next_col = max(0, min(self.env.width - 1, current[1] + dy))
                current = (next_row, next_col)
                path.append(current)
            else:
                break
        
        # 简化路径显示
        if len(actions) > 0:
            print(f"策略路径: {actions[:5]}{'...' if len(actions) > 5 else ''}")
            print(f"最终位置: {path[-1]}")
            
            if path[-1] == self.env.goal_state:
                print("状态: 成功到达目标")
            else:
                print("状态: 未到达目标")

# 创建训练服务实例
training_service = TrainingService()

@app.route('/')
def index():
    """主页面"""
    return render_template('index.html')

@app.route('/api/start_training', methods=['POST'])
def start_training():
    """开始训练API"""
    data = request.json
    algorithm = data.get('algorithm', 'qlearning')
    parameters = data.get('parameters', {})
    
    success = training_service.start_training(algorithm, parameters)
    return jsonify({'success': success})

@app.route('/api/pause_training', methods=['POST'])
def pause_training():
    """暂停训练API"""
    training_service.pause_training()
    return jsonify({'success': True})

@app.route('/api/reset_training', methods=['POST'])
def reset_training():
    """重置训练API"""
    training_service.reset_training()
    return jsonify({'success': True})

@app.route('/api/status', methods=['GET'])
def get_status():
    """获取当前状态API"""
    status = training_service.get_current_status()
    return jsonify(status)

@app.route('/api/compare_algorithms', methods=['POST'])
def compare_algorithms():
    """比较两种算法"""
    data = request.json
    parameters = data.get('parameters', {})
    episodes = parameters.get('episodes', 1000)
    
    results = {}
    
    for algorithm_name, agent in training_service.agents.items():
        # 重置智能体
        agent.episode_rewards = []
        agent.episode_steps = []
        agent.episode_paths = []
        agent.q_table = {}
        
        # 设置参数
        agent.alpha = parameters.get('learningRate', 0.1)
        agent.gamma = parameters.get('discountFactor', 0.9)
        agent.epsilon = parameters.get('epsilon', 0.1)
        
        # 训练
        for episode in range(episodes):
            agent.train_episode()
        
        # 收集结果
        stats = agent.get_statistics()
        results[algorithm_name] = {
            'statistics': DataSerializer.serialize_data(stats),
            'episode_rewards': DataSerializer.serialize_data(agent.episode_rewards),
            'episode_steps': DataSerializer.serialize_data(agent.episode_steps),
            'policy': DataSerializer.serialize_data(agent.get_policy())
        }
    
    return jsonify(results)

@socketio.on('connect')
def handle_connect():
    """客户端连接"""
    print(f"客户端已连接: {request.sid}")
    emit('connected', {'message': '连接成功'})

@socketio.on('disconnect')
def handle_disconnect():
    """客户端断开连接"""
    print(f"客户端已断开: {request.sid}")

@socketio.on('request_status')
def handle_status_request():
    """处理状态请求"""
    status = training_service.get_current_status()
    emit('status_update', status)

@socketio.on('test_connection')
def handle_test_connection():
    """处理连接测试"""
    print("收到前端连接测试")
    emit('test_response', {'status': 'success', 'message': '连接正常'})

# 历史记录API已删除

@app.route('/api/training_status')
def get_training_status():
    """获取训练状态"""
    return jsonify({
        "state": training_service.state,
        "is_training": training_service.state == TrainingState.TRAINING,
        "current_episode": len(training_service.training_data),
        "statistics": training_service.current_agent.get_statistics() if training_service.current_agent else None
    })
