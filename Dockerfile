FROM python:3.12


# set workdir
WORKDIR /car-tracker-python

# set path
ENV PYTHONPATH=/car-tracker-python

# Copy
COPY /flask/ /flask/
COPY requirements.txt .

# venv
ENV VIRTUAL_ENV=/opt/venv
RUN python3 -m venv $VIRTUAL_ENV
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

RUN . /opt/venv/bin/activate && pip install -r requirements.txt

# locales
RUN apt-get update && \
    apt-get install -y locales && \
    sed -i -e 's/# de_DE.UTF-8 UTF-8/de_DE.UTF-8 UTF-8/' /etc/locale.gen && \
    dpkg-reconfigure --frontend=noninteractive locales


ENV LC_ALL=de_DE.UTF-8

# define the port number the container should expose
EXPOSE 5000

# run
ENTRYPOINT ["/opt/venv/bin/python", "/flask/app.py"]
