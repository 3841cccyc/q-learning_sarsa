import numpy as np
import random
from typing import Dict, List, Tuple, Any
from environment import CliffWalkingEnv

class QLearningAgent:
    """Q-learning算法实现"""
    
    def __init__(self, env: CliffWalkingEnv, learning_rate: float = 0.1, 
                 discount_factor: float = 0.9, epsilon: float = 0.1):
        self.env = env
        self.alpha = learning_rate
        self.gamma = discount_factor
        self.epsilon = epsilon
        
        # 初始化Q表
        self.q_table = {}
        self.episode_rewards = []
        self.episode_steps = []
        self.episode_paths = []
        
    def get_q_value(self, state: Tuple[int, int], action: str) -> float:
        """获取Q值"""
        return self.q_table.get((state, action), 0.0)
    
    def choose_action(self, state: Tuple[int, int]) -> str:
        """使用ε-贪婪策略选择动作"""
        if random.random() < self.epsilon:
            return random.choice(self.env.actions)
        else:
            q_values = [self.get_q_value(state, action) for action in self.env.actions]
            max_q = max(q_values)
            best_actions = [action for action, q in zip(self.env.actions, q_values) if q == max_q]
            return random.choice(best_actions)
    
    def update(self, state: Tuple[int, int], action: str, reward: float, next_state: Tuple[int, int]):
        """更新Q值"""
        current_q = self.get_q_value(state, action)
        max_next_q = max([self.get_q_value(next_state, a) for a in self.env.actions])
        new_q = current_q + self.alpha * (reward + self.gamma * max_next_q - current_q)
        self.q_table[(state, action)] = new_q
    
    def train_episode(self) -> Dict[str, Any]:
        """训练一个回合"""
        state = self.env.reset()
        total_reward = 0
        steps = 0
        path = [state]
        
        while True:
            action = self.choose_action(state)
            next_state, reward, done, info = self.env.step(action)
            self.update(state, action, reward, next_state)
            
            state = next_state
            total_reward += reward
            steps += 1
            path.append(state)
            
            if done:
                break
        
        episode_data = {
            'total_reward': total_reward,
            'steps': steps,
            'path': path,
            'success': next_state == self.env.goal_state
        }
        
        self.episode_rewards.append(total_reward)
        self.episode_steps.append(steps)
        self.episode_paths.append(path)
        
        return episode_data
    
    def get_policy(self) -> Dict[Tuple[int, int], str]:
        """获取学习到的策略"""
        policy = {}
        for state in [(i, j) for i in range(self.env.height) for j in range(self.env.width)]:
            if state not in self.env.cliff_states and state != self.env.goal_state:
                q_values = [self.get_q_value(state, action) for action in self.env.actions]
                best_action = self.env.actions[np.argmax(q_values)]
                policy[state] = best_action
        return policy
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取训练统计信息"""
        if not self.episode_rewards:
            return {}
        
        recent_rewards = self.episode_rewards[-100:] if len(self.episode_rewards) >= 100 else self.episode_rewards
        recent_steps = self.episode_steps[-100:] if len(self.episode_steps) >= 100 else self.episode_steps
        
        return {
            'total_episodes': len(self.episode_rewards),
            'average_reward': np.mean(recent_rewards),
            'average_steps': np.mean(recent_steps),
            'success_rate': sum(1 for path in self.episode_paths[-100:] if path[-1] == self.env.goal_state) / len(self.episode_paths[-100:]) if self.episode_paths else 0,
            'convergence_episode': self._find_convergence_episode()
        }
    
    def _find_convergence_episode(self) -> int:
        """找到收敛的回合数"""
        if len(self.episode_rewards) < 50:
            return len(self.episode_rewards)
        
        window_size = 50
        for i in range(window_size, len(self.episode_rewards)):
            recent_rewards = self.episode_rewards[i-window_size:i]
            if np.std(recent_rewards) < 5:  # 标准差小于5认为收敛
                return i
        return len(self.episode_rewards)


class SarsaAgent:
    """SARSA算法实现"""
    
    def __init__(self, env: CliffWalkingEnv, learning_rate: float = 0.1, 
                 discount_factor: float = 0.9, epsilon: float = 0.1):
        self.env = env
        self.alpha = learning_rate
        self.gamma = discount_factor
        self.epsilon = epsilon
        
        # 初始化Q表
        self.q_table = {}
        self.episode_rewards = []
        self.episode_steps = []
        self.episode_paths = []
        
    def get_q_value(self, state: Tuple[int, int], action: str) -> float:
        """获取Q值"""
        return self.q_table.get((state, action), 0.0)
    
    def choose_action(self, state: Tuple[int, int]) -> str:
        """使用ε-贪婪策略选择动作"""
        if random.random() < self.epsilon:
            return random.choice(self.env.actions)
        else:
            q_values = [self.get_q_value(state, action) for action in self.env.actions]
            max_q = max(q_values)
            best_actions = [action for action, q in zip(self.env.actions, q_values) if q == max_q]
            return random.choice(best_actions)
    
    def update(self, state: Tuple[int, int], action: str, reward: float, 
               next_state: Tuple[int, int], next_action: str):
        """更新Q值"""
        current_q = self.get_q_value(state, action)
        next_q = self.get_q_value(next_state, next_action)
        new_q = current_q + self.alpha * (reward + self.gamma * next_q - current_q)
        self.q_table[(state, action)] = new_q
    
    def train_episode(self) -> Dict[str, Any]:
        """训练一个回合"""
        state = self.env.reset()
        action = self.choose_action(state)
        total_reward = 0
        steps = 0
        path = [state]
        
        while True:
            next_state, reward, done, info = self.env.step(action)
            next_action = self.choose_action(next_state)
            self.update(state, action, reward, next_state, next_action)
            
            state, action = next_state, next_action
            total_reward += reward
            steps += 1
            path.append(state)
            
            if done:
                break
        
        episode_data = {
            'total_reward': total_reward,
            'steps': steps,
            'path': path,
            'success': next_state == self.env.goal_state
        }
        
        self.episode_rewards.append(total_reward)
        self.episode_steps.append(steps)
        self.episode_paths.append(path)
        
        return episode_data
    
    def get_policy(self) -> Dict[Tuple[int, int], str]:
        """获取学习到的策略"""
        policy = {}
        for state in [(i, j) for i in range(self.env.height) for j in range(self.env.width)]:
            if state not in self.env.cliff_states and state != self.env.goal_state:
                q_values = [self.get_q_value(state, action) for action in self.env.actions]
                best_action = self.env.actions[np.argmax(q_values)]
                policy[state] = best_action
        return policy
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取训练统计信息"""
        if not self.episode_rewards:
            return {}
        
        recent_rewards = self.episode_rewards[-100:] if len(self.episode_rewards) >= 100 else self.episode_rewards
        recent_steps = self.episode_steps[-100:] if len(self.episode_steps) >= 100 else self.episode_steps
        
        return {
            'total_episodes': len(self.episode_rewards),
            'average_reward': np.mean(recent_rewards),
            'average_steps': np.mean(recent_steps),
            'success_rate': sum(1 for path in self.episode_paths[-100:] if path[-1] == self.env.goal_state) / len(self.episode_paths[-100:]) if self.episode_paths else 0,
            'convergence_episode': self._find_convergence_episode()
        }
    
    def _find_convergence_episode(self) -> int:
        """找到收敛的回合数"""
        if len(self.episode_rewards) < 50:
            return len(self.episode_rewards)
        
        window_size = 50
        for i in range(window_size, len(self.episode_rewards)):
            recent_rewards = self.episode_rewards[i-window_size:i]
            if np.std(recent_rewards) < 5:  # 标准差小于5认为收敛
                return i
        return len(self.episode_rewards)

