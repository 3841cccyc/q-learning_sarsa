/*
 * 学习曲线坐标定义：
 * - 横坐标（X轴）：回合数（episode），范围：1 到 总回合数
 * - 纵坐标（Y轴）：累计奖励（total_reward），范围：-120 到 10
 * 
 * 训练记录字段：
 * - 回合（episode）：当前回合数
 * - 算法（algorithm）：使用的算法（Q-learning 或 SARSA）
 * - 总奖励（total_reward）：该回合的累计奖励
 * - 步数（steps）：到达目标所需的步数
 * - 成功（success）：是否成功到达目标（true/false）
 * - 时间（timestamp）：训练时间戳
 */

// 全局变量
let socket;
let learningChart;
let currentAlgorithm = 'qlearning';
let isTraining = false;
let episodeData = [];

// 初始化
document.addEventListener('DOMContentLoaded', function() {
    console.log('页面加载完成，开始初始化...');
    initializeSocket();
    initializeChart();
    initializeGrid();
    setupEventListeners();
    enableDebugMode();
});

// 启用调试模式
function enableDebugMode() {
    console.log('启用调试模式...');
    
    // 添加网络状态检查
    setInterval(function() {
        if (socket && socket.connected) {
            console.log('WebSocket状态: 已连接');
        } else {
            console.log('WebSocket状态: 未连接');
        }
    }, 10000);
    
    // 添加数据监控
    setInterval(function() {
        console.log('当前训练状态:', isTraining);
        console.log('已处理回合数:', episodeData.length);
        console.log('图表数据点数:', learningChart ? (learningChart.data[0] ? learningChart.data[0].x.length : 0) : 0);
    }, 15000);
    
    // 添加错误恢复机制
    window.recoverFromError = function() {
        console.log('尝试恢复连接...');
        if (socket) {
            socket.disconnect();
            setTimeout(() => {
                socket.connect();
            }, 1000);
        }
    };
    
    // 添加连接测试响应
    if (socket) {
        socket.on('test_response', function(data) {
            console.log('连接测试响应:', data);
        });
    }
}

// WebSocket连接
function initializeSocket() {
    console.log('初始化WebSocket连接...');
    
    socket = io('http://localhost:8081', {
        transports: ['websocket', 'polling'],
        timeout: 20000,
        forceNew: true
    });
    
    socket.on('connect', function() {
        console.log('WebSocket连接成功');
        updateStatus('已连接', 'connected');
    });
    
    socket.on('disconnect', function() {
        console.log('WebSocket连接断开');
        updateStatus('连接断开', 'disconnected');
    });
    
    socket.on('episode_update', function(data) {
        console.log('========== 收到回合更新事件 ==========');
        console.log('完整数据对象:', data);
        console.log('Episode:', data?.episode, 'Type:', typeof data?.episode);
        console.log('Total Reward:', data?.total_reward, 'Type:', typeof data?.total_reward);
        console.log('Steps:', data?.steps);
        console.log('Success:', data?.success);
        
        // 添加数据验证
        if (!data) {
            console.error('❌ 数据为空');
            return;
        }
        
        if (typeof data.episode !== 'number' && typeof data.episode !== 'string') {
            console.error('❌ 无效的回合数据，episode类型错误:', typeof data.episode, data);
            return;
        }
        
        // 使用 requestAnimationFrame 优化更新
        requestAnimationFrame(() => {
            handleEpisodeUpdate(data);
        });
    });
    
    socket.on('training_complete', function(data) {
        console.log('训练完成:', data);
        requestAnimationFrame(() => {
            handleTrainingComplete(data);
        });
    });
    
    socket.on('training_error', function(data) {
        console.error('训练错误:', data);
        alert('训练过程中出现错误: ' + data.message);
        isTraining = false;
        updateStatus('训练错误', 'error');
    });
    
    socket.on('connect_error', function(error) {
        console.error('连接错误:', error);
        updateStatus('连接失败', 'error');
        setTimeout(() => {
            if (!socket.connected) {
                console.log('尝试重新连接...');
                socket.connect();
            }
        }, 3000);
    });
    
    socket.emit('test_connection');
}

// 初始化图表（使用Plotly.js）
function initializeChart() {
    const chartDiv = document.getElementById('learningChart');
    if (!chartDiv) {
        console.error('找不到图表容器');
        return;
    }
    
    console.log('初始化Plotly.js交互式图表');
    
    // Plotly图表布局配置
    const layout = {
        title: {
            text: '学习曲线',
            font: { 
                size: 16,
                color: '#2c3e50'
            },
            x: 0.5,
            xanchor: 'center'
        },
        xaxis: {
            title: {
                text: '回合数（Episode）',
                font: { size: 12, weight: 'bold' }
            },
            range: [0, 1000],
            showgrid: true,
            gridcolor: 'rgba(0, 0, 0, 0.05)',
            zeroline: false
        },
        yaxis: {
            title: {
                text: '累计奖励（Total Reward）',
                font: { size: 12, weight: 'bold' }
            },
            range: [-120, 10],
            showgrid: true,
            gridcolor: 'rgba(0, 0, 0, 0.05)',
            zeroline: false
        },
        hovermode: 'closest',
        showlegend: true,
        legend: {
            x: 0,
            y: 1,
            traceorder: 'normal',
            font: { size: 11 }
        },
        // Plotly内置的交互配置
        dragmode: 'zoom',  // 默认模式：拖拽缩放
        selectdirection: 'diagonal',  // 选择方向
        plot_bgcolor: 'white',
        paper_bgcolor: 'white',
        margin: {
            l: 60,
            r: 30,
            t: 60,
            b: 60
        }
    };
    
    // Plotly图表配置（工具栏和控制选项）
    const config = {
        displayModeBar: true,  // 显示工具栏
        displaylogo: false,    // 隐藏Plotly logo
        modeBarButtonsToRemove: ['lasso2d', 'select2d'],  // 移除不常用的按钮
        responsive: true,      // 响应式布局
        toImageButtonOptions: {
            format: 'png',
            filename: 'learning_curve',
            height: 600,
            width: 1200,
            scale: 2
        },
        // 可用的工具栏按钮：
        // zoom, pan, select, lassoSelect, zoomIn, zoomOut, autoScale, resetScale
    };
    
    // 初始化数据（两条线：原始数据和移动平均）
    const data = [
        {
            x: [],
            y: [],
            type: 'scatter',
            mode: 'lines',
            name: '累计奖励（原始）',
            line: {
                color: '#3498db',
                width: 1.5,
                shape: 'linear'
            },
            hovertemplate: '<b>%{fullData.name}</b><br>' +
                         '回合: %{x}<br>' +
                         '奖励: %{y:.2f}<extra></extra>',
            showlegend: true
        },
        {
            x: [],
            y: [],
            type: 'scatter',
            mode: 'lines',
            name: '移动平均（窗口=10）',
            line: {
                color: '#e74c3c',
                width: 2,
                shape: 'spline'
            },
            hovertemplate: '<b>%{fullData.name}</b><br>' +
                         '回合: %{x}<br>' +
                         '平均奖励: %{y:.2f}<extra></extra>',
            showlegend: true
        }
    ];
    
    // 创建Plotly图表
    Plotly.newPlot('learningChart', data, layout, config);
    
    // 保存图表引用（Plotly返回的是div元素，不是图表对象）
    learningChart = {
        element: chartDiv,
        data: data,
        layout: layout,
        config: config
    };
    
    console.log('Plotly交互式图表初始化完成');
    console.log('交互功能：滚轮缩放、拖拽平移、双击重置、工具栏控制');
}

// 初始化网格
function initializeGrid() {
    const gridContainer = document.getElementById('gridWorld');
    if (!gridContainer) {
        console.error('找不到网格容器');
        return;
    }
    
    gridContainer.innerHTML = '';
    
    const height = 4;
    const width = 12;
    
    for (let row = 0; row < height; row++) {
        for (let col = 0; col < width; col++) {
            const cell = document.createElement('div');
            cell.className = 'grid-cell';
            cell.id = `cell-${row}-${col}`;
            
            // 标记起始位置
            if (row === height - 1 && col === 0) {
                cell.classList.add('start');
                cell.textContent = 'S';
            }
            // 标记目标位置
            else if (row === height - 1 && col === width - 1) {
                cell.classList.add('goal');
                cell.textContent = 'G';
            }
            // 标记悬崖
            else if (row === height - 1 && col > 0 && col < width - 1) {
                cell.classList.add('cliff');
                cell.textContent = '×';
            }
            
            gridContainer.appendChild(cell);
        }
    }
}

// 设置事件监听器
function setupEventListeners() {
    // 算法选择
    document.querySelectorAll('input[name="algorithm"]').forEach(radio => {
        radio.addEventListener('change', function() {
            currentAlgorithm = this.value;
        });
    });
    
    // 控制按钮
    document.getElementById('startBtn').addEventListener('click', startTraining);
    document.getElementById('pauseBtn').addEventListener('click', pauseTraining);
    document.getElementById('resetBtn').addEventListener('click', resetTraining);
    document.getElementById('compareBtn').addEventListener('click', compareAlgorithms);
}

// 开始训练
function startTraining() {
    if (isTraining) return;
    
    const parameters = {
        algorithm: currentAlgorithm,
        parameters: {
            learningRate: parseFloat(document.getElementById('learningRate').value),
            discountFactor: parseFloat(document.getElementById('discountFactor').value),
            epsilon: parseFloat(document.getElementById('epsilon').value),
            episodes: parseInt(document.getElementById('episodes').value)
        }
    };
    
    fetch('/api/start_training', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(parameters)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            isTraining = true;
            updateStatus('训练中...', 'training');
            updateButtons(true);
            clearChart();
            clearTable();
            episodeData = [];
            console.log('训练已开始，参数:', parameters);
        }
    })
    .catch(error => {
        console.error('启动训练失败:', error);
        updateStatus('启动失败', 'error');
    });
}

// 暂停训练
function pauseTraining() {
    fetch('/api/pause_training', {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            isTraining = false;
            updateStatus('已暂停', 'paused');
            updateButtons(false);
        }
    })
    .catch(error => {
        console.error('暂停训练失败:', error);
    });
}

// 重置训练
function resetTraining() {
    fetch('/api/reset_training', {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            isTraining = false;
            updateStatus('已重置', 'idle');
            updateButtons(false);
            clearChart();
            clearGrid();
            clearTable();
            episodeData = [];
            console.log('训练已重置');
        }
    })
    .catch(error => {
        console.error('重置训练失败:', error);
    });
}

// 对比算法
function compareAlgorithms() {
    const parameters = {
        learningRate: parseFloat(document.getElementById('learningRate').value),
        discountFactor: parseFloat(document.getElementById('discountFactor').value),
        epsilon: parseFloat(document.getElementById('epsilon').value),
        episodes: parseInt(document.getElementById('episodes').value)
    };
    
    fetch('/api/compare_algorithms', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ parameters })
    })
    .then(response => response.json())
    .then(data => {
        displayComparisonResults(data);
    })
    .catch(error => {
        console.error('算法对比失败:', error);
    });
}

// 处理回合更新
function handleEpisodeUpdate(data) {
    console.log('========== 处理回合更新 ==========');
    console.log('接收到的数据:', data);
    console.log('Episode:', data.episode, 'Type:', typeof data.episode);
    console.log('Total Reward:', data.total_reward, 'Type:', typeof data.total_reward);
    
    try {
        // 更新指标
        const episode = parseInt(data.episode) || 0;
        const reward = parseFloat(data.total_reward) || 0;
        const steps = parseInt(data.steps) || 0;
        
        console.log('解析后的值 - Episode:', episode, 'Reward:', reward, 'Steps:', steps);
        
        // 更新指标显示
        const currentEpisodeEl = document.getElementById('currentEpisode');
        const totalRewardEl = document.getElementById('totalReward');
        const currentStepsEl = document.getElementById('currentSteps');
        const successRateEl = document.getElementById('successRate');
        
        if (currentEpisodeEl) currentEpisodeEl.textContent = episode;
        if (totalRewardEl) totalRewardEl.textContent = reward.toFixed(1);
        if (currentStepsEl) currentStepsEl.textContent = steps;
        
        // 更新成功率
        const successRate = (data.statistics && data.statistics.success_rate) ? 
                           data.statistics.success_rate * 100 : 0;
        if (successRateEl) successRateEl.textContent = successRate.toFixed(1) + '%';
        
        // 更新图表（使用Plotly.js）
        console.log('开始更新图表，learningChart存在:', !!learningChart, 'episode:', episode);
        
        if (learningChart && learningChart.data && episode > 0) {
            try {
                // Plotly.js使用数组格式存储数据
                // 添加原始数据点
                learningChart.data[0].x.push(episode);
                learningChart.data[0].y.push(reward);
                
                // 计算移动平均（窗口大小=10）
                const windowSize = 10;
                let movingAverage = reward;
                
                if (learningChart.data[0].y.length >= windowSize) {
                    // 获取最近windowSize个数据点
                    const recentRewards = learningChart.data[0].y.slice(-windowSize);
                    const sum = recentRewards.reduce((acc, val) => acc + val, 0);
                    movingAverage = sum / recentRewards.length;
                } else if (learningChart.data[0].y.length > 1) {
                    // 如果数据点少于窗口大小，使用所有数据的平均
                    const sum = learningChart.data[0].y.reduce((acc, val) => acc + val, 0);
                    movingAverage = sum / learningChart.data[0].y.length;
                }
                
                // 添加移动平均数据点
                learningChart.data[1].x.push(episode);
                learningChart.data[1].y.push(movingAverage);
                
                // 限制显示的数据点数量（保持性能）
                const maxPoints = 2000;
                if (learningChart.data[0].x.length > maxPoints) {
                    const removeCount = learningChart.data[0].x.length - maxPoints;
                    learningChart.data[0].x = learningChart.data[0].x.slice(removeCount);
                    learningChart.data[0].y = learningChart.data[0].y.slice(removeCount);
                    learningChart.data[1].x = learningChart.data[1].x.slice(removeCount);
                    learningChart.data[1].y = learningChart.data[1].y.slice(removeCount);
                }
                
                // 使用Plotly.extendTraces高效更新图表（只添加新点，不重绘全部）
                // extendTraces会自动更新DOM中的数据，保持同步
                Plotly.extendTraces('learningChart', {
                    x: [[episode], [episode]],
                    y: [[reward], [movingAverage]]
                }, [0, 1]);  // 更新两个trace（原始数据和移动平均）
                
                // 更新本地数据引用（从DOM中读取最新数据，保持同步）
                const chartDiv = document.getElementById('learningChart');
                if (chartDiv && chartDiv.data) {
                    learningChart.data = chartDiv.data;
                }
                
                // 每10个回合输出一次调试信息
                if (episode % 10 === 0) {
                    console.log(`图表更新: 回合 ${episode}, 奖励 ${reward.toFixed(2)}, 数据点数量 ${learningChart.data[0].x.length}`);
                }
                
                console.log('Plotly图表已更新，当前数据点数:', learningChart.data[0].x.length);
                
            } catch (error) {
                console.error('更新图表时出错:', error);
                console.error('错误堆栈:', error.stack);
            }
        } else {
            if (!learningChart) {
                console.warn('图表未初始化，无法更新');
            } else if (episode <= 0) {
                console.warn('回合数无效:', episode);
            }
        }
        
        // 更新网格
        if (data.current_position && Array.isArray(data.current_position) && 
            data.current_position.length === 2 && 
            data.path && Array.isArray(data.path)) {
            updateGridPosition(data.current_position, data.path);
        }
        
        // 更新表格
        addTableRow(data);
        
        // 保存数据
        episodeData.push(data);
        console.log('回合更新处理完成，总数据点:', episodeData.length);
        
    } catch (error) {
        console.error('处理回合更新时出错:', error);
        console.error('错误堆栈:', error.stack);
    }
}

// 处理训练完成
function handleTrainingComplete(data) {
    console.log('========== 训练完成事件触发 ==========');
    console.log('处理训练完成:', data);
    
    isTraining = false;
    updateStatus('训练完成', 'completed');
    updateButtons(false);
    
    // 显示所有训练数据到表格
    console.log('训练完成，显示所有训练数据...');
    displayAllTrainingData();
    
    // 确保图表显示完整的学习曲线（Plotly会自动显示所有数据）
    if (learningChart && episodeData.length > 0) {
        console.log(`训练完成，共 ${episodeData.length} 个数据点`);
        // Plotly图表已经包含了所有数据，无需额外更新
    }
    
    // 检查resultsSection元素是否存在
    const resultsSection = document.getElementById('resultsSection');
    
    if (!resultsSection) {
        console.error('找不到resultsSection元素');
        alert('错误：找不到结果显示区域！');
        return;
    }
    
    // 强制显示结果区域
    resultsSection.style.display = 'block';
    resultsSection.style.visibility = 'visible';
    resultsSection.style.opacity = '1';
    
    // 确保数据格式正确
    if (data && data.final_statistics) {
        displayFinalResults(data);
    } else {
        console.error('训练完成数据格式错误:', data);
        resultsSection.innerHTML = `
            <div style="padding: 20px; color: #e74c3c;">
                <h3>训练完成，但结果数据格式错误</h3>
                <p>接收到的数据: ${JSON.stringify(data, null, 2)}</p>
            </div>
        `;
    }
}

// 更新网格位置
function updateGridPosition(currentPos, path) {
    // 清除之前的路径和智能体
    document.querySelectorAll('.grid-cell.path, .grid-cell.agent').forEach(cell => {
        cell.classList.remove('path', 'agent');
        cell.style.animation = '';
    });
    
    // 显示路径（带延迟动画）
    if (path && path.length > 0) {
        path.forEach((pos, index) => {
            setTimeout(() => {
                const cell = document.getElementById(`cell-${pos[0]}-${pos[1]}`);
                if (cell && !cell.classList.contains('start') && 
                    !cell.classList.contains('goal') && 
                    !cell.classList.contains('cliff')) {
                    cell.classList.add('path');
                }
            }, index * 30);
        });
    }
    
    // 显示当前智能体位置
    if (currentPos && currentPos.length === 2) {
        const cell = document.getElementById(`cell-${currentPos[0]}-${currentPos[1]}`);
        if (cell) {
            cell.classList.add('agent');
            cell.style.animation = 'pulse 0.5s ease-in-out';
            setTimeout(() => {
                cell.style.animation = '';
            }, 500);
        }
    }
}

// 更新状态
function updateStatus(text, status) {
    const statusText = document.getElementById('statusText');
    const statusDot = document.querySelector('.status-dot');
    
    if (statusText) statusText.textContent = text;
    
    if (statusDot) {
        statusDot.className = 'status-dot';
        if (status === 'connected' || status === 'training') {
            statusDot.style.backgroundColor = '#27ae60';
        } else if (status === 'completed') {
            statusDot.style.backgroundColor = '#3498db';
        } else if (status === 'error') {
            statusDot.style.backgroundColor = '#e74c3c';
        }
    }
}

// 更新按钮状态
function updateButtons(training) {
    const startBtn = document.getElementById('startBtn');
    const pauseBtn = document.getElementById('pauseBtn');
    const resetBtn = document.getElementById('resetBtn');
    
    if (startBtn) startBtn.disabled = training;
    if (pauseBtn) pauseBtn.disabled = !training;
    if (resetBtn) resetBtn.disabled = false;
}

// 清空图表（Plotly.js版本）
function clearChart() {
    if (!learningChart || !learningChart.data) {
        console.warn('无法清空图表：图表未初始化');
        return;
    }
    
    // 清空Plotly图表数据
    learningChart.data[0].x = [];
    learningChart.data[0].y = [];
    learningChart.data[1].x = [];
    learningChart.data[1].y = [];
    
    // 重置轴范围
    const update = {
        x: [[], []],
        y: [[], []]
    };
    
    const layout = {
        'xaxis.range': [0, 1000],
        'yaxis.range': [-120, 10]
    };
    
    Plotly.update('learningChart', update, layout);
    console.log('Plotly图表已清空');
}

// 清空网格
function clearGrid() {
    document.querySelectorAll('.grid-cell.path').forEach(cell => {
        cell.classList.remove('path');
    });
    document.querySelectorAll('.grid-cell.agent').forEach(cell => {
        cell.classList.remove('agent');
    });
}

// 清空表格
function clearTable() {
    document.getElementById('dataTableBody').innerHTML = '';
}

// 添加表格行
function addTableRow(data) {
    const tbody = document.getElementById('dataTableBody');
    if (!tbody) {
        console.error('找不到表格tbody元素');
        return;
    }
    
    const row = document.createElement('tr');
    const now = new Date();
    const timeString = now.toLocaleTimeString('zh-CN', { 
        hour: '2-digit', 
        minute: '2-digit', 
        second: '2-digit' 
    });
    
    // 格式化奖励显示
    const reward = parseFloat(data.total_reward) || 0;
    const rewardStr = reward.toFixed(2);
    
    // 添加成功/失败的样式类
    const successClass = data.success ? 'success' : 'failure';
    row.className = successClass;
    
    row.innerHTML = `
        <td>${data.episode || 0}</td>
        <td>${currentAlgorithm.toUpperCase()}</td>
        <td>${rewardStr}</td>
        <td>${data.steps || 0}</td>
        <td class="success-indicator">${data.success ? '✓' : '✗'}</td>
        <td>${timeString}</td>
    `;
    
    // 添加新行到表格顶部
    if (tbody.firstChild) {
        tbody.insertBefore(row, tbody.firstChild);
    } else {
        tbody.appendChild(row);
    }
    
    // 限制表格显示的记录数
    const maxVisibleRows = 200;
    while (tbody.children.length > maxVisibleRows) {
        tbody.removeChild(tbody.lastChild);
    }
    
    // 自动滚动到顶部显示最新数据
    const tableContainer = document.querySelector('.table-container');
    if (tableContainer) {
        tableContainer.scrollTop = 0;
    }
    
    console.log('表格行已添加，回合:', data.episode, '奖励:', rewardStr);
}

// 显示所有训练数据到表格（训练完成后调用）
function displayAllTrainingData() {
    const tbody = document.getElementById('dataTableBody');
    if (!tbody) {
        console.error('找不到表格tbody元素');
        return;
    }
    
    console.log(`准备显示所有训练数据，共 ${episodeData.length} 条记录`);
    
    // 按回合数排序（从大到小）
    const sortedData = [...episodeData].sort((a, b) => (b.episode || 0) - (a.episode || 0));
    
    // 显示所有数据（最多500条）
    sortedData.forEach((data, index) => {
        if (index < 500) {
            addTableRow(data);
        }
    });
    
    console.log(`已显示 ${Math.min(sortedData.length, 500)} 条训练记录`);
}

// 显示最终结果
function displayFinalResults(data) {
    console.log('========== displayFinalResults 开始 ==========');
    console.log('显示最终结果，接收到的数据:', data);
    
    const resultsSection = document.getElementById('resultsSection');
    
    if (!resultsSection) {
        console.error('找不到resultsSection元素');
        return;
    }
    
    resultsSection.style.display = 'block';
    resultsSection.style.visibility = 'visible';
    resultsSection.style.opacity = '1';
    
    const qlearningResults = document.getElementById('qlearningResults');
    const sarsaResults = document.getElementById('sarsaResults');
    
    if (!qlearningResults || !sarsaResults) {
        console.error('找不到结果显示元素');
        return;
    }
    
    if (data.final_statistics) {
        const stats = data.final_statistics;
        const resultsHtml = `
            <div class="result-item">
                <strong>总回合数:</strong> ${stats.total_episodes || data.total_episodes || 0}
            </div>
            <div class="result-item">
                <strong>平均奖励:</strong> ${stats.average_reward !== undefined && stats.average_reward !== null ? stats.average_reward.toFixed(2) : 'N/A'}
            </div>
            <div class="result-item">
                <strong>平均步数:</strong> ${stats.average_steps !== undefined && stats.average_steps !== null ? stats.average_steps.toFixed(2) : 'N/A'}
            </div>
            <div class="result-item">
                <strong>成功率:</strong> ${stats.success_rate !== undefined && stats.success_rate !== null ? (stats.success_rate * 100).toFixed(1) + '%' : 'N/A'}
            </div>
            <div class="result-item">
                <strong>收敛回合:</strong> ${stats.convergence_episode || 'N/A'}
            </div>
        `;
        
        if (currentAlgorithm === 'qlearning') {
            qlearningResults.innerHTML = resultsHtml;
        } else {
            sarsaResults.innerHTML = resultsHtml;
        }
        
        // 滚动到结果区域
        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
}

// 显示对比结果
function displayComparisonResults(data) {
    const resultsSection = document.getElementById('resultsSection');
    resultsSection.style.display = 'block';
    
    const qlearningResults = document.getElementById('qlearningResults');
    const sarsaResults = document.getElementById('sarsaResults');
    
    // Q-learning结果
    if (data.qlearning) {
        const stats = data.qlearning.statistics;
        qlearningResults.innerHTML = `
            <div class="result-item">
                <strong>总回合数:</strong> ${stats.total_episodes}
            </div>
            <div class="result-item">
                <strong>平均奖励:</strong> ${stats.average_reward.toFixed(2)}
            </div>
            <div class="result-item">
                <strong>平均步数:</strong> ${stats.average_steps.toFixed(2)}
            </div>
            <div class="result-item">
                <strong>成功率:</strong> ${(stats.success_rate * 100).toFixed(1)}%
            </div>
        `;
    }
    
    // SARSA结果
    if (data.sarsa) {
        const stats = data.sarsa.statistics;
        sarsaResults.innerHTML = `
            <div class="result-item">
                <strong>总回合数:</strong> ${stats.total_episodes}
            </div>
            <div class="result-item">
                <strong>平均奖励:</strong> ${stats.average_reward.toFixed(2)}
            </div>
            <div class="result-item">
                <strong>平均步数:</strong> ${stats.average_steps.toFixed(2)}
            </div>
            <div class="result-item">
                <strong>成功率:</strong> ${(stats.success_rate * 100).toFixed(1)}%
            </div>
        `;
    }
}
