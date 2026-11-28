SOJIB EDITOR WEBSITE

এই রিপোজিটরিতে Flask website, Admin Dashboard, Project management, Contact form এবং PostgreSQL support যোগ করা হয়েছে।

Deploy:
1. Render Dashboard-এ গিয়ে New > Blueprint নির্বাচন করুন।
2. GitHub repository sdsojibgaming-a11y/sojib-editor-website connect করুন।
3. Render স্বয়ংক্রিয়ভাবে render.yaml পড়ে web service ও database তৈরি করবে।
4. Deploy শেষ হলে Render Shell-এ ADMIN_USERNAME এবং ADMIN_PASSWORD environment variables সেট করে চালান:
   flask --app app create-admin

Local:
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   py app.py

Admin password কখনো GitHub code-এ লিখবেন না। SECRET_KEY Render generate করবে।
