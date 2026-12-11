#!/usr/bin/env python
import os
import sys
import django # pyright: ignore[reportMissingModuleSource]

# Add paths
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'sistema_almacen'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')

django.setup()

from django.core.management import execute_from_command_line # pyright: ignore[reportMissingModuleSource]

if __name__ == '__main__':
    execute_from_command_line(sys.argv)

