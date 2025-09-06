@echo off
REM AI Email Assistant Deployment Script for Windows
REM This script handles the complete deployment of the AI Email Assistant system

setlocal enabledelayedexpansion

REM Configuration
set PROJECT_NAME=ai-email-assistant
set BACKEND_DIR=backend
set FRONTEND_DIR=frontend
set DOCKER_COMPOSE_FILE=docker-compose.yml

REM Functions
:log_info
echo [INFO] %~1
goto :eof

:log_success
echo [SUCCESS] %~1
goto :eof

:log_warning
echo [WARNING] %~1
goto :eof

:log_error
echo [ERROR] %~1
goto :eof

:check_requirements
call :log_info "Checking system requirements..."

REM Check if Docker is installed
docker --version >nul 2>&1
if errorlevel 1 (
    call :log_error "Docker is not installed. Please install Docker Desktop first."
    exit /b 1
)

REM Check if Docker Compose is installed
docker-compose --version >nul 2>&1
if errorlevel 1 (
    call :log_error "Docker Compose is not installed. Please install Docker Compose first."
    exit /b 1
)

REM Check if required files exist
if not exist "%DOCKER_COMPOSE_FILE%" (
    call :log_error "Docker Compose file not found: %DOCKER_COMPOSE_FILE%"
    exit /b 1
)

call :log_success "All requirements satisfied"
goto :eof

:setup_environment
call :log_info "Setting up environment files..."

REM Backend environment
if not exist "%BACKEND_DIR%\.env" (
    if exist "%BACKEND_DIR%\env.example" (
        copy "%BACKEND_DIR%\env.example" "%BACKEND_DIR%\.env" >nul
        call :log_warning "Created %BACKEND_DIR%\.env from example. Please update with your API keys."
    ) else (
        call :log_error "Backend environment example file not found"
        exit /b 1
    )
) else (
    call :log_info "Backend environment file already exists"
)

REM Frontend environment
if not exist "%FRONTEND_DIR%\.env" (
    if exist "%FRONTEND_DIR%\env.example" (
        copy "%FRONTEND_DIR%\env.example" "%FRONTEND_DIR%\.env" >nul
        call :log_info "Created %FRONTEND_DIR%\.env from example"
    ) else (
        call :log_warning "Frontend environment example file not found"
    )
) else (
    call :log_info "Frontend environment file already exists"
)
goto :eof

:build_images
call :log_info "Building Docker images..."

docker-compose build --no-cache

if errorlevel 1 (
    call :log_error "Failed to build Docker images"
    exit /b 1
)

call :log_success "Docker images built successfully"
goto :eof

:start_services
call :log_info "Starting services..."

docker-compose up -d

if errorlevel 1 (
    call :log_error "Failed to start services"
    exit /b 1
)

call :log_success "Services started successfully"
goto :eof

:wait_for_services
call :log_info "Waiting for services to be ready..."

REM Wait for database
call :log_info "Waiting for database..."
set timeout=60
:wait_db
if %timeout% leq 0 (
    call :log_error "Database failed to start within timeout"
    exit /b 1
)
docker-compose exec -T postgres pg_isready -U postgres >nul 2>&1
if not errorlevel 1 (
    call :log_success "Database is ready"
    goto :wait_backend
)
timeout /t 2 >nul
set /a timeout-=2
goto :wait_db

:wait_backend
REM Wait for backend
call :log_info "Waiting for backend API..."
set timeout=60
:wait_api
if %timeout% leq 0 (
    call :log_error "Backend API failed to start within timeout"
    exit /b 1
)
curl -f http://localhost:8000/health >nul 2>&1
if not errorlevel 1 (
    call :log_success "Backend API is ready"
    goto :wait_frontend
)
timeout /t 2 >nul
set /a timeout-=2
goto :wait_api

:wait_frontend
REM Wait for frontend
call :log_info "Waiting for frontend..."
set timeout=60
:wait_web
if %timeout% leq 0 (
    call :log_warning "Frontend may not be ready yet, but continuing..."
    goto :show_status
)
curl -f http://localhost:3000 >nul 2>&1
if not errorlevel 1 (
    call :log_success "Frontend is ready"
    goto :show_status
)
timeout /t 2 >nul
set /a timeout-=2
goto :wait_web

:show_status
call :log_info "Checking service status..."

echo.
echo === Service Status ===
docker-compose ps

echo.
echo === Service URLs ===
echo Frontend: http://localhost:3000
echo Backend API: http://localhost:8000
echo API Documentation: http://localhost:8000/docs
echo Database: localhost:5432
echo Redis: localhost:6379

echo.
echo === Health Checks ===

REM Check backend health
curl -f http://localhost:8000/health >nul 2>&1
if not errorlevel 1 (
    call :log_success "Backend API is healthy"
) else (
    call :log_error "Backend API is not responding"
)

REM Check frontend health
curl -f http://localhost:3000 >nul 2>&1
if not errorlevel 1 (
    call :log_success "Frontend is healthy"
) else (
    call :log_warning "Frontend may not be ready yet"
)
goto :eof

:show_logs
call :log_info "Showing service logs..."
docker-compose logs --tail=50
goto :eof

:stop_services
call :log_info "Stopping services..."
docker-compose down
call :log_success "Services stopped"
goto :eof

:cleanup
call :log_info "Cleaning up..."
docker-compose down -v
docker system prune -f
call :log_success "Cleanup completed"
goto :eof

:run_migrations
call :log_info "Running database migrations..."
docker-compose exec backend alembic upgrade head
if errorlevel 1 (
    call :log_warning "Database migrations may have failed, but continuing..."
) else (
    call :log_success "Database migrations completed"
)
goto :eof

REM Main script
if "%1"=="deploy" goto :deploy
if "%1"=="start" goto :start
if "%1"=="stop" goto :stop
if "%1"=="restart" goto :restart
if "%1"=="status" goto :status
if "%1"=="logs" goto :logs
if "%1"=="cleanup" goto :cleanup
if "%1"=="help" goto :help
if "%1"=="" goto :deploy

:deploy
call :log_info "Starting AI Email Assistant deployment..."
call :check_requirements
if errorlevel 1 exit /b 1
call :setup_environment
if errorlevel 1 exit /b 1
call :build_images
if errorlevel 1 exit /b 1
call :start_services
if errorlevel 1 exit /b 1
call :wait_for_services
if errorlevel 1 exit /b 1
call :run_migrations
call :show_status
call :log_success "Deployment completed successfully!"
goto :end

:start
call :log_info "Starting services..."
call :start_services
if errorlevel 1 exit /b 1
call :wait_for_services
if errorlevel 1 exit /b 1
call :show_status
goto :end

:stop
call :stop_services
goto :end

:restart
call :log_info "Restarting services..."
call :stop_services
call :start_services
if errorlevel 1 exit /b 1
call :wait_for_services
if errorlevel 1 exit /b 1
call :show_status
goto :end

:status
call :show_status
goto :end

:logs
call :show_logs
goto :end

:cleanup
call :cleanup
goto :end

:help
echo Usage: %0 [command]
echo.
echo Commands:
echo   deploy   - Full deployment (default)
echo   start    - Start services
echo   stop     - Stop services
echo   restart  - Restart services
echo   status   - Show service status
echo   logs     - Show service logs
echo   cleanup  - Stop and clean up everything
echo   help     - Show this help message
goto :end

:end
endlocal
