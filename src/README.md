# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Teacher login to sign up or unregister students

## Teacher login configuration

Set `TEACHER_CREDENTIALS` to a JSON object mapping teacher usernames to
passwords before starting the application. For local development:

```sh
export TEACHER_CREDENTIALS='{"teacher1":"replace-with-a-private-password"}'
```

Do not commit real credentials. Use your deployment's secret manager for
deployed environments. Set `COOKIE_SECURE=true` when serving the app over
HTTPS; leave it unset for local HTTP development. Teacher sessions expire
after eight hours and are cleared when the server restarts.

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Run the application:

   ```
   python app.py
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                      |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------ |
| GET    | `/activities`                                                     | Public activity details and participant lists    |
| GET    | `/auth/status`                                                    | Check whether the current session is authenticated |
| POST   | `/auth/login`                                                     | Log in with a teacher username and password      |
| POST   | `/auth/logout`                                                    | End the current teacher session                 |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Teacher-only student signup                     |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Teacher-only student unregister             |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
