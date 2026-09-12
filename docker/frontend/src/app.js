const API_BASE_URL = '/api';
const MAX_TASK_LENGTH = 500;

// State management
let tasks = [];
let currentFilter = 'all';

// DOM Elements
const taskInput = document.getElementById('taskInput');
const addTaskBtn = document.getElementById('addTaskBtn');
const taskList = document.getElementById('taskList');
const taskCount = document.getElementById('taskCount');
const filterBtns = document.querySelectorAll('.filter-btn');
const errorMessage = document.getElementById('errorMessage');
const loadingIndicator = document.getElementById('loadingIndicator');

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    loadTasks();
    setupEventListeners();
});

// Event Listeners
function setupEventListeners() {
    addTaskBtn.addEventListener('click', addTask);
    taskInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            addTask();
        }
    });

    filterBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            filterBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            currentFilter = btn.dataset.filter;
            renderTasks();
        });
    });
}

// API Functions
async function fetchTasks() {
    try {
        showLoading(true);
        const response = await fetch(`${API_BASE_URL}/tasks`);
        if (!response.ok) {
            throw new Error(await readApiError(response, 'Failed to load tasks'));
        }
        const data = await response.json();
        return Array.isArray(data.tasks) ? data.tasks : [];
    } catch (error) {
        console.error('Error fetching tasks:', error);
        showError(error.message || 'Failed to load tasks. Make sure the backend is running.');
        return [];
    } finally {
        showLoading(false);
    }
}

async function createTask(text) {
    try {
        const response = await fetch(`${API_BASE_URL}/tasks`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ text, completed: false }),
        });

        if (!response.ok) {
            throw new Error(await readApiError(response, 'Failed to create task'));
        }

        const data = await response.json();
        return data.task || data;
    } catch (error) {
        console.error('Error creating task:', error);
        showError(error.message || 'Failed to create task. Please try again.');
        throw error;
    }
}

async function updateTask(id, updates) {
    try {
        const response = await fetch(`${API_BASE_URL}/tasks/${id}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(updates),
        });

        if (!response.ok) {
            throw new Error(await readApiError(response, 'Failed to update task'));
        }

        const data = await response.json();
        return data.task || data;
    } catch (error) {
        console.error('Error updating task:', error);
        showError(error.message || 'Failed to update task. Please try again.');
        throw error;
    }
}

async function deleteTask(id) {
    try {
        const response = await fetch(`${API_BASE_URL}/tasks/${id}`, {
            method: 'DELETE',
        });

        if (!response.ok) {
            throw new Error(await readApiError(response, 'Failed to delete task'));
        }

        return true;
    } catch (error) {
        console.error('Error deleting task:', error);
        showError(error.message || 'Failed to delete task. Please try again.');
        throw error;
    }
}

// Task Management Functions
async function loadTasks() {
    tasks = await fetchTasks();
    renderTasks();
}

async function addTask() {
    const text = taskInput.value.trim();
    if (!text) {
        showError('Please enter a task description.');
        return;
    }
    if (text.length > MAX_TASK_LENGTH) {
        showError(`Task text cannot exceed ${MAX_TASK_LENGTH} characters.`);
        return;
    }

    try {
        showLoading(true);
        const newTask = await createTask(text);
        tasks.unshift(newTask);
        taskInput.value = '';
        renderTasks();
        hideError();
    } catch (error) {
        // Error already handled in createTask
    } finally {
        showLoading(false);
    }
}

async function toggleTask(id) {
    const task = tasks.find(t => t.id === id || t._id === id);
    if (!task) return;

    const updates = { completed: !task.completed };
    try {
        const updatedTask = await updateTask(id, updates);
        const index = tasks.findIndex(t => (t.id === id || t._id === id));
        if (index !== -1) {
            tasks[index] = updatedTask;
        }
        renderTasks();
    } catch (error) {
        // Error already handled in updateTask
    }
}

async function removeTask(id) {
    if (!confirm('Are you sure you want to delete this task?')) {
        return;
    }

    try {
        await deleteTask(id);
        tasks = tasks.filter(t => (t.id !== id && t._id !== id));
        renderTasks();
    } catch (error) {
        // Error already handled in deleteTask
    }
}

// Rendering Functions
function renderTasks() {
    const filteredTasks = getFilteredTasks();
    
    if (filteredTasks.length === 0) {
        taskList.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">📝</div>
                <p>No tasks found. Add a new task to get started!</p>
            </div>
        `;
    } else {
        taskList.innerHTML = filteredTasks.map(task => createTaskElement(task)).join('');
        
        // Attach event listeners to new elements
        filteredTasks.forEach(task => {
            const id = task.id || task._id;
            const checkbox = document.querySelector(`[data-task-id="${id}"] .task-checkbox`);
            const deleteBtn = document.querySelector(`[data-task-id="${id}"] .delete-btn`);
            
            if (checkbox) {
                checkbox.addEventListener('change', () => toggleTask(id));
            }
            if (deleteBtn) {
                deleteBtn.addEventListener('click', () => removeTask(id));
            }
        });
    }

    updateTaskCount();
}

function createTaskElement(task) {
    const id = task.id || task._id;
    const text = task.text || task.title || task.description || 'Untitled Task';
    const completed = task.completed || false;
    
    return `
        <div class="task-item ${completed ? 'completed' : ''}" data-task-id="${id}">
            <input 
                type="checkbox" 
                class="task-checkbox" 
                ${completed ? 'checked' : ''}
            >
            <span class="task-text">${escapeHtml(text)}</span>
            <div class="task-actions">
                <button class="btn btn-danger btn-small delete-btn">Delete</button>
            </div>
        </div>
    `;
}

function getFilteredTasks() {
    switch (currentFilter) {
        case 'active':
            return tasks.filter(task => !task.completed);
        case 'completed':
            return tasks.filter(task => task.completed);
        default:
            return tasks;
    }
}

function updateTaskCount() {
    const total = tasks.length;
    const active = tasks.filter(t => !t.completed).length;
    const completed = tasks.filter(t => t.completed).length;
    
    taskCount.textContent = `${total} tasks (${active} active, ${completed} completed)`;
}

// Utility Functions
async function readApiError(response, fallback) {
    try {
        const data = await response.json();
        if (data && data.error) {
            return data.error;
        }
    } catch (error) {
        // Response was not JSON; use the fallback message.
    }
    return fallback;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showError(message) {
    errorMessage.textContent = message;
    errorMessage.style.display = 'block';
}

function hideError() {
    errorMessage.style.display = 'none';
}

function showLoading(show) {
    loadingIndicator.style.display = show ? 'block' : 'none';
}
