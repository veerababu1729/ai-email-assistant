#!/bin/bash

# AI Email Assistant Deployment Script
# This script handles the complete deployment of the AI Email Assistant system

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="ai-email-assistant"
BACKEND_DIR="backend"
FRONTEND_DIR="frontend"
DOCKER_COMPOSE_FILE="docker-compose.yml"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_requirements() {
    log_info "Checking system requirements..."
    
    # Check if Docker is installed
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    # Check if Docker Compose is installed
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    # Check if required files exist
    if [ ! -f "$DOCKER_COMPOSE_FILE" ]; then
        log_error "Docker Compose file not found: $DOCKER_COMPOSE_FILE"
        exit 1
    fi
    
    log_success "All requirements satisfied"
}

setup_environment() {
    log_info "Setting up environment files..."
    
    # Backend environment
    if [ ! -f "$BACKEND_DIR/.env" ]; then
        if [ -f "$BACKEND_DIR/env.example" ]; then
            cp "$BACKEND_DIR/env.example" "$BACKEND_DIR/.env"
            log_warning "Created $BACKEND_DIR/.env from example. Please update with your API keys."
        else
            log_error "Backend environment example file not found"
            exit 1
        fi
    else
        log_info "Backend environment file already exists"
    fi
    
    # Frontend environment
    if [ ! -f "$FRONTEND_DIR/.env" ]; then
        if [ -f "$FRONTEND_DIR/env.example" ]; then
            cp "$FRONTEND_DIR/env.example" "$FRONTEND_DIR/.env"
            log_info "Created $FRONTEND_DIR/.env from example"
        else
            log_warning "Frontend environment example file not found"
        fi
    else
        log_info "Frontend environment file already exists"
    fi
}

build_images() {
    log_info "Building Docker images..."
    
    docker-compose build --no-cache
    
    if [ $? -eq 0 ]; then
        log_success "Docker images built successfully"
    else
        log_error "Failed to build Docker images"
        exit 1
    fi
}

start_services() {
    log_info "Starting services..."
    
    # Start services in detached mode
    docker-compose up -d
    
    if [ $? -eq 0 ]; then
        log_success "Services started successfully"
    else
        log_error "Failed to start services"
        exit 1
    fi
}

wait_for_services() {
    log_info "Waiting for services to be ready..."
    
    # Wait for database
    log_info "Waiting for database..."
    timeout=60
    while [ $timeout -gt 0 ]; do
        if docker-compose exec -T postgres pg_isready -U postgres &> /dev/null; then
            log_success "Database is ready"
            break
        fi
        sleep 2
        timeout=$((timeout - 2))
    done
    
    if [ $timeout -le 0 ]; then
        log_error "Database failed to start within timeout"
        exit 1
    fi
    
    # Wait for backend
    log_info "Waiting for backend API..."
    timeout=60
    while [ $timeout -gt 0 ]; do
        if curl -f http://localhost:8000/health &> /dev/null; then
            log_success "Backend API is ready"
            break
        fi
        sleep 2
        timeout=$((timeout - 2))
    done
    
    if [ $timeout -le 0 ]; then
        log_error "Backend API failed to start within timeout"
        exit 1
    fi
    
    # Wait for frontend
    log_info "Waiting for frontend..."
    timeout=60
    while [ $timeout -gt 0 ]; do
        if curl -f http://localhost:3000 &> /dev/null; then
            log_success "Frontend is ready"
            break
        fi
        sleep 2
        timeout=$((timeout - 2))
    done
    
    if [ $timeout -le 0 ]; then
        log_warning "Frontend may not be ready yet, but continuing..."
    fi
}

run_migrations() {
    log_info "Running database migrations..."
    
    # Run Alembic migrations
    docker-compose exec backend alembic upgrade head
    
    if [ $? -eq 0 ]; then
        log_success "Database migrations completed"
    else
        log_warning "Database migrations may have failed, but continuing..."
    fi
}

show_status() {
    log_info "Checking service status..."
    
    echo ""
    echo "=== Service Status ==="
    docker-compose ps
    
    echo ""
    echo "=== Service URLs ==="
    echo "Frontend: http://localhost:3000"
    echo "Backend API: http://localhost:8000"
    echo "API Documentation: http://localhost:8000/docs"
    echo "Database: localhost:5432"
    echo "Redis: localhost:6379"
    
    echo ""
    echo "=== Health Checks ==="
    
    # Check backend health
    if curl -f http://localhost:8000/health &> /dev/null; then
        log_success "Backend API is healthy"
    else
        log_error "Backend API is not responding"
    fi
    
    # Check frontend health
    if curl -f http://localhost:3000 &> /dev/null; then
        log_success "Frontend is healthy"
    else
        log_warning "Frontend may not be ready yet"
    fi
}

show_logs() {
    log_info "Showing service logs..."
    docker-compose logs --tail=50
}

stop_services() {
    log_info "Stopping services..."
    docker-compose down
    log_success "Services stopped"
}

cleanup() {
    log_info "Cleaning up..."
    docker-compose down -v
    docker system prune -f
    log_success "Cleanup completed"
}

# Main script
main() {
    case "${1:-deploy}" in
        "deploy")
            log_info "Starting AI Email Assistant deployment..."
            check_requirements
            setup_environment
            build_images
            start_services
            wait_for_services
            run_migrations
            show_status
            log_success "Deployment completed successfully!"
            ;;
        "start")
            log_info "Starting services..."
            start_services
            wait_for_services
            show_status
            ;;
        "stop")
            stop_services
            ;;
        "restart")
            log_info "Restarting services..."
            stop_services
            start_services
            wait_for_services
            show_status
            ;;
        "status")
            show_status
            ;;
        "logs")
            show_logs
            ;;
        "cleanup")
            cleanup
            ;;
        "help")
            echo "Usage: $0 [command]"
            echo ""
            echo "Commands:"
            echo "  deploy   - Full deployment (default)"
            echo "  start    - Start services"
            echo "  stop     - Stop services"
            echo "  restart  - Restart services"
            echo "  status   - Show service status"
            echo "  logs     - Show service logs"
            echo "  cleanup  - Stop and clean up everything"
            echo "  help     - Show this help message"
            ;;
        *)
            log_error "Unknown command: $1"
            echo "Use '$0 help' for available commands"
            exit 1
            ;;
    esac
}

# Run main function
main "$@"
