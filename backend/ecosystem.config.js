module.exports = {
  apps: [{
    name: 'frame-tv-backend',
    script: 'main.py',
    interpreter: './venv/bin/python',
    cwd: '/Users/jesselumarie/code/frame-tv-webapp/backend',
    instances: 1,
    autorestart: true,
    watch: false,
    max_memory_restart: '1G',
    env: {
      PYTHONPATH: '/Users/jesselumarie/code/frame-tv-webapp/backend'
    },
    env_production: {
      PYTHONPATH: '/Users/jesselumarie/code/frame-tv-webapp/backend'
    },
    error_file: './logs/err.log',
    out_file: './logs/out.log',
    log_file: './logs/combined.log',
    time: true
  }]
}