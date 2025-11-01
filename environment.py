import numpy as np
from typing import Tuple, List, Dict, Any

class CliffWalkingEnv:
    """悬崖行走环境"""
    
    def __init__(self, height: int = 4, width: int = 12):
        self.height = height
        self.width = width
        self.start_state = (height - 1, 0)
        self.goal_state = (height - 1, width - 1)
        self.cliff_states = [(height - 1, i) for i in range(1, width - 1)]
        
        # 动作定义
        self.actions = ['up', 'down', 'left', 'right']
        self.action_effects = {
            'up': (-1, 0),
            'down': (1, 0),
            'left': (0, -1),
            'right': (0, 1)
        }
        
        self.state = self.start_state
        self.episode_rewards = []
        self.episode_steps = []
        
    def reset(self) -> Tuple[int, int]:
        """重置环境到初始状态"""
        self.state = self.start_state
        return self.state
    
    def step(self, action: str) -> Tuple[Tuple[int, int], float, bool, Dict[str, Any]]:
        """执行动作并返回结果"""
        if action not in self.actions:
            raise ValueError(f"Invalid action: {action}")
        
        # 计算新位置
        dx, dy = self.action_effects[action]
        new_row = max(0, min(self.height - 1, self.state[0] + dx))
        new_col = max(0, min(self.width - 1, self.state[1] + dy))
        new_state = (new_row, new_col)
        
        # 检查是否掉入悬崖
        if new_state in self.cliff_states:
            reward = -100
            done = True
            self.state = self.start_state
        elif new_state == self.goal_state:
            reward = 0
            done = True
            self.state = new_state
        else:
            reward = -1
            done = False
            self.state = new_state
        
        info = {
            'is_cliff': new_state in self.cliff_states,
            'is_goal': new_state == self.goal_state,
            'action': action
        }
        
        return self.state, reward, done, info
    
    def render(self) -> np.ndarray:
        """可视化当前环境状态"""
        grid = np.zeros((self.height, self.width))
        grid[self.start_state] = 1  # 起点
        grid[self.goal_state] = 2   # 终点
        for cliff in self.cliff_states:
            grid[cliff] = -1  # 悬崖
        grid[self.state] = 3  # 当前位置
        return grid
    
    def get_state_index(self, state: Tuple[int, int]) -> int:
        """将状态转换为索引"""
        return state[0] * self.width + state[1]
    
    def get_state_from_index(self, index: int) -> Tuple[int, int]:
        """将索引转换为状态"""
        return (index // self.width, index % self.width)
    
    def is_valid_state(self, state: Tuple[int, int]) -> bool:
        """检查状态是否有效"""
        row, col = state
        return 0 <= row < self.height and 0 <= col < self.width

