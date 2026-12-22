# NayaGhar 🏠
### Find a place that feels like home.

NayaGhar is a web application built to make finding affordable accommodation easier for students and working professionals.

Whether someone is looking for a PG, hostel, room, or flat, NayaGhar aims to bring suitable options together in one place.

The project is currently focused on Pune, Maharashtra, with the goal of making the property search process simpler and more convenient.

## What NayaGhar Offers

- **User Accounts:** Users can register and log in to access the platform.
- **Separate User Roles:** Dedicated experiences for tenants and property owners.
- **Property Listings:** Owners can add their rooms, PGs, hostels, and flats.
- **Property Search:** Users can browse properties and filter them by locality, property type, rent, and gender preference.
- **Property Details:** Visitors can view information about individual properties.
- **Property Approval:** Newly submitted listings go through an admin approval process before appearing publicly.
- **Tenant Enquiries:** Interested tenants can send enquiries about properties.
- **User Dashboards:** Separate dashboards help tenants and owners manage their activities.
- **Property Management:** Owners can edit or delete their own listings.

## Built With

The project is being developed using:

- **Python** – Main programming language
- **Django** – Backend web framework
- **MySQL** – Database
- **HTML and CSS** – Frontend development
- **Git and GitHub** – Version control and project management

## Project Structure

```text
NayaGhar/
├── config/
├── listings/
│   ├── migrations/
│   ├── static/
│   ├── templates/
│   ├── models.py
│   ├── views.py
│   └── urls.py
├── manage.py
├── requirements.txt
└── README.md
```

## Getting Started

Want to run NayaGhar on your local machine? Follow these steps.

### 1. Clone the repository

```bash
git clone https://github.com/sarthak-jain-7/NayaGhar_project.git
cd NayaGhar_project
```

### 2. Set up a virtual environment

```bash
python -m venv venv
```

For Windows, activate it using:

```powershell
venv\Scripts\activate
```

### 3. Install the required packages

```bash
pip install -r requirements.txt
```

### 4. Set up environment variables

Create a `.env` file in the project's root directory and add your local configuration:

```env
DJANGO_SECRET_KEY=your_secret_key
DB_NAME=NayaGhar_db
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_HOST=localhost
DB_PORT=3306
```

Replace the sample values with your own credentials. Keep this file private and never upload it to GitHub.

### 5. Create the MySQL database

Create a database named `NayaGhar_db` in your local MySQL server.

### 6. Apply database migrations

```bash
python manage.py migrate
```

### 7. Run the application

```bash
python manage.py runserver
```

Once the server starts, visit:

`http://127.0.0.1:8000/`

## Current Development Status

NayaGhar is an ongoing project. The core property listing, user account, dashboard, and enquiry workflows are being developed and improved.

## What's Coming Next

Some areas planned for future development include:

- Completing and improving email verification through OTP.
- Making property discovery easier.
- Adding actual property photos and more detailed listings.
- Improving the overall user experience and mobile responsiveness.
- Deploying the application for public access.

## About the Developer

**Sarthak Jain**

GitHub: [sarthak-jain-7](https://github.com/sarthak-jain-7)

NayaGhar is a project focused on solving a practical problem through web development while building hands-on experience with Django, databases, and full-stack application development.