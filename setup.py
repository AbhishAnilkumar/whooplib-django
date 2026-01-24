from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name='whooplib-django',
    version='0.1.0',
    author='Abhish Anilkumar',
    author_email='abhish0210@gmail.com',  
    description='Unofficial Django integration for Whoop API',
    long_description=long_description,
    long_description_content_type="text/markdown",
    url='https://github.com/AbhishAnilkumar/whooplib-django',
    packages=find_packages(exclude=['testproject', 'testproject.*']),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Framework :: Django",
        "Framework :: Django :: 4.0",
        "Framework :: Django :: 4.1",
        "Framework :: Django :: 4.2",
        "Framework :: Django :: 5.0",
    ],
    python_requires='>=3.8',
    install_requires=[
        'Django>=4.0',
        'requests>=2.28.0',
        'python-dateutil>=2.8.0', 
    ],
    include_package_data=True,
)