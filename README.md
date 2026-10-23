# FactWise Team Project Planner

## About the Project

The **FactWise Team Project Planner** is a Python-based application built with Django to help teams organize their work, manage project boards, and keep track of tasks.

The idea behind the project is to provide a simple way to manage users and teams, assign tasks to the right people, and track their progress from start to finish. It also includes validation to prevent common issues, such as duplicate usernames, invalid team members, and closing a project board before all its tasks are completed.

I used local JSON files to store application data, so the project can run on a local machine without requiring an external database for its main functionality. Django handles the HTTP requests, while separate service classes contain the core application logic.

## What the Application Can Do

- **Manage users:** Create users, view user details, update display names, and find the teams a user belongs to.
- **Manage teams:** Create and update teams, view team information, and add or remove members.
- **Manage project boards:** Create boards for teams and list their open boards.
- **Track tasks:** Add tasks to boards, assign them to team members, and update their status.
- **Validate requests:** Check input data and prevent duplicate records or invalid operations.
- **Control board closure:** A board can only be closed after all its tasks have been marked as complete.
- **Export project reports:** Generate a text file containing board details, task statuses, and assignee information.
- **Save data locally:** Store application records in JSON files so they remain available between requests.

## Technologies Used

- **Python** — application logic and validation
- **Django** — HTTP endpoints and request handling
- **JSON** — local storage for application records
- **unittest** — automated testing of the service classes

## Project Structure

The project is organized into separate files to keep the API layer, business logic, storage, and tests easy to understand and maintain.

```text
factwise-python/
├── config/                       # Django project settings and URLs
├── planner/                      # API views and endpoint routing
├── db/                           # Local application data (created at runtime)
├── out/                          # Generated board reports
├── user_base.py                  # Base class for user operations
├── user_service.py               # User management logic
├── team_base.py                  # Base class for team operations
├── team_service.py               # Team management logic
├── project_board_base.py         # Base class for board operations
├── project_board_service.py      # Board and task management logic
├── storage.py                    # JSON file storage utilities
├── test_user_service.py          # User service tests
├── test_team_service.py          # Team service tests
├── test_project_board_service.py # Board and task tests
├── manage.py                     # Django management commands
├── requirements.txt              # Python dependencies
└── README.md                     # Project documentation
```

## Getting Started

Follow these steps to run the project locally. The commands below are for Windows PowerShell.

### 1. Create a virtual environment

From the project root, run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install the dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Check the Django configuration

```powershell
python manage.py check
```

### 4. Start the server

```powershell
python manage.py runserver
```

Once the server starts, the API is available at:

`http://127.0.0.1:8000/`

Application records are stored through `JSONStorage` in the `db/` directory. Board export reports are saved in `out/`.

## API Endpoints

All endpoints currently use **POST** requests with JSON request bodies. The general URL format is:

`/api/<resource>/<action>/`

### User APIs

| Operation | Endpoint |
|---|---|
| Create a user | `/api/users/create/` |
| List users | `/api/users/list/` |
| View user details | `/api/users/describe/` |
| Update a user | `/api/users/update/` |
| List a user's teams | `/api/users/teams/` |

Example request to create a user:

```json
{
  "name": "example_user",
  "display_name": "Example User"
}
```

The `name` field identifies the username, while `display_name` is the name shown to other users.

### Team APIs

| Operation | Endpoint |
|---|---|
| Create a team | `/api/teams/create/` |
| List teams | `/api/teams/list/` |
| View team details | `/api/teams/describe/` |
| Update a team | `/api/teams/update/` |
| Add team members | `/api/teams/add-users/` |
| Remove team members | `/api/teams/remove-users/` |
| List team members | `/api/teams/users/` |

Example request to create a team:

```json
{
  "name": "engineering",
  "description": "Engineering team",
  "admin": "<existing-user-id>"
}
```

The administrator must already exist as a user.

### Project Board and Task APIs

| Operation | Endpoint |
|---|---|
| Create a project board | `/api/boards/create/` |
| List a team's open boards | `/api/boards/list/` |
| Close a board | `/api/boards/close/` |
| Add a task | `/api/boards/add-task/` |
| Update task status | `/api/boards/update-task-status/` |
| Export a board | `/api/boards/export/` |

Example request to create a board:

```json
{
  "name": "Website project",
  "description": "Tasks for the website project",
  "team_id": "<existing-team-id>"
}
```

Example request to add a task:

```json
{
  "board_id": "<existing-board-id>",
  "title": "Implement login",
  "description": "Implement and test the login functionality",
  "user_id": "<existing-team-member-id>"
}
```

Example request to update a task's status:

```json
{
  "id": "<existing-task-id>",
  "