# Contributing to AdvWireless Studio

Thank you for your interest in contributing! This project is part of CPSC 7760 at Yale University (Spring 2026).

## Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+
- Docker & Docker Compose (for local development)

### Setup Development Environment

1. **Clone the repository**
   ```bash
   git clone https://github.com/YOUR_USERNAME/advwireless-studio.git
   cd advwireless-studio
   ```

2. **Backend setup**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -e .[dev]
   ```

3. **Frontend setup**
   ```bash
   cd web
   npm install
   ```

4. **Run locally with Docker Compose**
   ```bash
   docker compose up
   ```
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

## Code Standards

### Python
- **Linting**: `ruff check api/ studio/ wireless_stress_test/`
- **Type Checking**: `mypy api/ studio/`
- **Formatting**: Follow PEP 8

### TypeScript/React
- **ESLint**: `cd web && npm run lint`
- **Type Checking**: `cd web && npm run type-check`
- **Format**: Prettier auto-formatting on commit

## Making Changes

1. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes** and test locally

3. **Run tests & validation**
   ```bash
   # Backend
   source .venv/bin/activate
   ruff check .
   mypy .

   # Frontend
   cd web
   npm run type-check
   npm run build
   ```

4. **Commit with clear messages**
   ```bash
   git commit -m "feat: add your feature description"
   ```
   Follow [Conventional Commits](https://www.conventionalcommits.org/)

5. **Push and create a Pull Request**
   ```bash
   git push origin feature/your-feature-name
   ```

## Report Issues

- Use GitHub Issues for bug reports or feature requests
- Include:
  - Clear description of the issue
  - Steps to reproduce (if applicable)
  - Expected vs. actual behavior
  - Environment info (OS, Python version, Node version)

## Questions?

Open a GitHub Discussion or contact the maintainers.

---

**Note**: This is an academic project. All contributions should align with Yale University's academic integrity policies.
