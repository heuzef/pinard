#!/bin/bash
# Update, generate and publish the website with Django
cd ~/GIT/pinard
pkill -f runserver
git pull
django-admin runserver 80
