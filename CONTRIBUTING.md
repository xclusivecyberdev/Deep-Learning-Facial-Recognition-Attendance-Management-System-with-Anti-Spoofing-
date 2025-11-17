# Contributing to Facial Recognition Attendance System

Thank you for your interest in contributing! This document provides guidelines for contributing to this project.

## Code of Conduct

### Our Pledge

We are committed to providing a welcoming and inclusive environment for all contributors.

### Standards

- Use welcoming and inclusive language
- Be respectful of differing viewpoints
- Accept constructive criticism gracefully
- Focus on what is best for the community
- Show empathy towards other community members

## How to Contribute

### Reporting Bugs

Before creating bug reports, please check existing issues. When creating a bug report, include:

- **Clear title and description**
- **Steps to reproduce**
- **Expected behavior**
- **Actual behavior**
- **System information** (OS, Python version, GPU, etc.)
- **Screenshots** if applicable
- **Error logs**

### Suggesting Features

Feature suggestions are welcome! Please provide:

- **Clear use case**
- **Detailed description**
- **Potential implementation approach**
- **Alternatives considered**

### Pull Requests

1. **Fork the repository**
2. **Create a feature branch** (`git checkout -b feature/amazing-feature`)
3. **Make your changes**
4. **Add tests** for new functionality
5. **Ensure tests pass** (`pytest`)
6. **Update documentation** as needed
7. **Commit your changes** (`git commit -m 'Add amazing feature'`)
8. **Push to branch** (`git push origin feature/amazing-feature`)
9. **Open a Pull Request**

### Coding Standards

#### Python Code Style

- Follow **PEP 8** style guide
- Use **type hints** where possible
- Maximum line length: **88 characters** (Black formatter)
- Use **docstrings** for all functions, classes, and modules

```python
def example_function(param1: str, param2: int) -> bool:
    """
    Brief description of function.

    Args:
        param1: Description of param1
        param2: Description of param2

    Returns:
        Description of return value

    Raises:
        ValueError: When invalid input is provided
    """
    pass
```

#### JavaScript/React Code Style

- Use **ESLint** and **Prettier**
- Follow **Airbnb style guide**
- Use **functional components** and **hooks**
- Use **TypeScript** for new components

#### Git Commit Messages

- Use present tense ("Add feature" not "Added feature")
- Use imperative mood ("Move cursor to..." not "Moves cursor to...")
- First line: brief summary (50 chars or less)
- Second line: blank
- Following lines: detailed description

```
Add real-time video streaming feature

- Implement WebSocket connection for live feeds
- Add camera stream management
- Update frontend to display multiple streams
- Add tests for streaming functionality
```

### Testing

All new features must include tests:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=backend --cov-report=html

# Run specific test
pytest tests/test_face_detection.py
```

### Documentation

Update documentation for:

- New features
- API changes
- Configuration changes
- Deployment changes

Documentation locations:
- **User docs**: `docs/`
- **API docs**: Inline docstrings (auto-generated)
- **README**: For major features

## Development Setup

### Prerequisites

- Python 3.9+
- Node.js 16+
- Docker
- CUDA 11.8+ (for GPU support)

### Setup Steps

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/facial-recognition-attendance.git
cd facial-recognition-attendance

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Install pre-commit hooks
pre-commit install

# Setup database
python scripts/init_database.py

# Run tests
pytest
```

### Pre-commit Hooks

We use pre-commit hooks to ensure code quality:

```bash
# Install hooks
pre-commit install

# Run manually
pre-commit run --all-files
```

Hooks include:
- Black (code formatting)
- isort (import sorting)
- flake8 (linting)
- mypy (type checking)
- trailing whitespace removal
- end-of-file fixer

## Project Structure

```
├── backend/          # Backend API and services
│   ├── api/         # API endpoints
│   ├── core/        # Core ML modules
│   ├── models/      # Database models
│   ├── services/    # Business logic
│   └── utils/       # Utilities
├── frontend/        # React frontend
├── ml_training/     # Model training scripts
├── docs/           # Documentation
├── tests/          # Test files
├── scripts/        # Utility scripts
└── docker/         # Docker configurations
```

## Areas for Contribution

### High Priority

- [ ] Edge device support (Raspberry Pi, Jetson)
- [ ] Mobile app (React Native)
- [ ] Advanced analytics dashboard
- [ ] Multi-language support
- [ ] Integration with HR systems

### Medium Priority

- [ ] Voice-based attendance backup
- [ ] 3D face reconstruction
- [ ] Improved anti-spoofing models
- [ ] Performance optimizations
- [ ] Additional camera protocols

### Documentation

- [ ] Video tutorials
- [ ] Deployment guides for various platforms
- [ ] Architecture diagrams
- [ ] API usage examples
- [ ] Troubleshooting guides

## Ethical Guidelines

When contributing, please consider:

1. **Privacy**: Ensure features respect user privacy
2. **Security**: Follow security best practices
3. **Transparency**: Document data collection and usage
4. **Fairness**: Avoid bias in ML models
5. **Consent**: Support opt-in/opt-out mechanisms
6. **Compliance**: Consider GDPR, CCPA, BIPA requirements

## Review Process

1. **Automated checks** run on all PRs
2. **Code review** by maintainers
3. **Testing** on multiple platforms
4. **Documentation** review
5. **Merge** after approval

## Questions?

- Open a **Discussion** for general questions
- Create an **Issue** for bugs or features
- Join our **Discord** community
- Email: contributors@example.com

## Recognition

Contributors will be:
- Listed in CONTRIBUTORS.md
- Mentioned in release notes
- Credited in documentation

Thank you for contributing! 🎉
