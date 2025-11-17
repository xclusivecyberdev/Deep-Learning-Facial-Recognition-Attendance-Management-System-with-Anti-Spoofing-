# Installation Guide

## Table of Contents
1. [System Requirements](#system-requirements)
2. [Installation Methods](#installation-methods)
3. [Configuration](#configuration)
4. [Database Setup](#database-setup)
5. [Model Setup](#model-setup)
6. [Verification](#verification)

## System Requirements

### Minimum Requirements
- **OS**: Ubuntu 20.04+ / Windows 10+ / macOS 11+
- **CPU**: Intel i5 / AMD Ryzen 5 or better
- **RAM**: 8GB minimum, 16GB recommended
- **Storage**: 20GB free space
- **Python**: 3.9 or higher
- **GPU**: NVIDIA GPU with CUDA 11.8+ (recommended for production)

### Recommended Production Setup
- **CPU**: Intel i7/i9 or AMD Ryzen 7/9
- **RAM**: 32GB+
- **GPU**: NVIDIA RTX 3080/4080 or better
- **Storage**: 100GB+ SSD
- **Network**: 1Gbps connection

## Installation Methods

### Method 1: Docker Installation (Recommended)

This is the easiest and recommended method for production deployment.

#### Prerequisites
```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.23.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Install NVIDIA Docker (for GPU support)
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list
sudo apt-get update && sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker
```

#### Installation Steps

1. **Clone the Repository**
```bash
git clone https://github.com/yourusername/facial-recognition-attendance.git
cd facial-recognition-attendance
```

2. **Configure Environment**
```bash
# Copy environment template
cp config/.env.example config/.env

# Edit configuration (see Configuration section)
nano config/.env
```

3. **Start Services**
```bash
# Start all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f backend
```

4. **Initialize Database**
```bash
# Run migrations
docker-compose exec backend python scripts/init_database.py

# Create admin user
docker-compose exec backend python scripts/create_admin.py
```

### Method 2: Manual Installation

For development or custom deployments.

#### Step 1: Install System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y \
    python3.10 python3-pip python3-dev \
    libglib2.0-0 libsm6 libxext6 libxrender-dev \
    libgomp1 libgl1-mesa-glx git wget \
    postgresql postgresql-contrib \
    mongodb redis-server
```

**macOS:**
```bash
brew install python@3.10 postgresql mongodb-community redis
brew services start postgresql
brew services start mongodb-community
brew services start redis
```

#### Step 2: Clone and Setup Virtual Environment

```bash
# Clone repository
git clone https://github.com/yourusername/facial-recognition-attendance.git
cd facial-recognition-attendance

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip setuptools wheel
```

#### Step 3: Install Python Dependencies

```bash
# Install all dependencies
pip install -r requirements.txt

# For development, also install dev dependencies
pip install -r requirements-dev.txt  # If available
```

#### Step 4: Setup Databases

**PostgreSQL:**
```bash
# Create database and user
sudo -u postgres psql

# In PostgreSQL shell:
CREATE DATABASE attendance_db;
CREATE USER attendance_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE attendance_db TO attendance_user;
\q
```

**MongoDB:**
```bash
# Create database and user
mongosh

# In MongoDB shell:
use attendance_logs
db.createUser({
  user: "attendance_user",
  pwd: "your_password",
  roles: ["readWrite"]
})
```

#### Step 5: Configure Environment

```bash
# Copy environment template
cp config/.env.example config/.env

# Edit configuration
nano config/.env
```

Update the following critical settings:
```env
DATABASE_URL=postgresql://attendance_user:your_password@localhost:5432/attendance_db
MONGODB_URL=mongodb://attendance_user:your_password@localhost:27017/attendance_logs
REDIS_URL=redis://localhost:6379/0

SECRET_KEY=<generate-a-random-secret-key>
JWT_SECRET_KEY=<generate-another-random-key>
ENCRYPTION_KEY=<generate-32-byte-key>
```

#### Step 6: Initialize Database

```bash
# Run migrations
python scripts/init_database.py

# Create admin user
python scripts/create_admin.py
```

## Configuration

### Essential Configuration

Edit `config/.env` and configure the following:

#### 1. Security Settings
```env
SECRET_KEY=<generate using: python -c "import secrets; print(secrets.token_urlsafe(32))">
JWT_SECRET_KEY=<generate unique key>
ENCRYPTION_KEY=<generate 32-byte key>
```

#### 2. Database Connections
```env
DATABASE_URL=postgresql://user:pass@host:5432/dbname
MONGODB_URL=mongodb://user:pass@host:27017/dbname
REDIS_URL=redis://host:6379/0
```

#### 3. Face Recognition Settings
```env
FACE_DETECTION_MODEL=retinaface  # or mtcnn
FACE_RECOGNITION_MODEL=arcface   # or facenet
RECOGNITION_THRESHOLD=0.6
ANTISPOOFING_ENABLED=True
```

#### 4. Camera Configuration

Create `config/cameras.yaml`:
```yaml
cameras:
  - id: 1
    name: "Main Entrance"
    url: "rtsp://192.168.1.100:554/stream"
    location: "Building A - Floor 1"
    detection_threshold: 0.85
    liveness_required: true

  - id: 2
    name: "Side Door"
    url: "rtsp://192.168.1.101:554/stream"
    location: "Building A - Floor 1"
    detection_threshold: 0.85
    liveness_required: true
```

## Model Setup

### Option 1: Download Pre-trained Models

```bash
# Download all required models
python scripts/download_models.py

# This will download:
# - InsightFace models (face recognition)
# - RetinaFace model (face detection)
# - Anti-spoofing model (liveness detection)
```

### Option 2: Train Your Own Models

See [Model Training Guide](training.md) for detailed instructions.

## Verification

### 1. Check Backend

```bash
# Start backend server
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# Test health endpoint
curl http://localhost:8000/health

# Expected response:
# {"status":"healthy","service":"Facial Recognition Attendance System","version":"v1"}
```

### 2. Check Database Connections

```bash
# Test database connections
python scripts/test_connections.py

# Should show:
# ✓ PostgreSQL: Connected
# ✓ MongoDB: Connected
# ✓ Redis: Connected
```

### 3. Test Face Detection

```bash
# Test face detection with a sample image
python scripts/test_detection.py --image test_images/sample.jpg

# Should detect faces and display results
```

### 4. Access Web Dashboard

Open browser and navigate to:
- **Development**: http://localhost:3000
- **Production**: http://your-domain.com

Default admin credentials:
- Email: admin@example.com
- Password: Admin@123

**⚠️ CHANGE DEFAULT PASSWORD IMMEDIATELY!**

## Troubleshooting

### Common Issues

#### GPU Not Detected
```bash
# Check NVIDIA driver
nvidia-smi

# Check CUDA
python -c "import torch; print(torch.cuda.is_available())"

# If false, reinstall PyTorch with CUDA
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

#### Database Connection Errors
```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Check MongoDB status
sudo systemctl status mongod

# Check Redis status
sudo systemctl status redis
```

#### Import Errors
```bash
# Reinstall dependencies
pip install --force-reinstall -r requirements.txt
```

#### Camera Connection Issues
- Verify camera URL is accessible
- Check firewall settings
- Test with VLC or ffplay first

## Next Steps

After successful installation:
1. Read the [Configuration Guide](configuration.md)
2. Set up your first camera in [Camera Setup](camera-setup.md)
3. Enroll users via [User Management](user-management.md)
4. Configure alerts in [Alert Configuration](alerts.md)

## Support

If you encounter issues:
- Check [Troubleshooting Guide](troubleshooting.md)
- Review logs in `data/logs/`
- Open an issue on GitHub
- Contact support: support@example.com
