# PiTrac-Flask
Flask based web application to interface with the PiTrac launch monitor system

# Running the Flask server
To run the Flask web app, you must have a local installation of Python. Run the setup-py.py script to create a virtual environment and install the required python modules for the project. 

`python3 setup-py.py`

Next, source the virtual environment. 

#### On Unix-like systems:

`source <venv-path>/bin/activate`

#### On Windows systems:

`<venv-path>\Scripts\activate`
or
`<venv-path>\Scripts\activate.ps1`

Then, from within the virtual environment, run the run.py script. 

`python3 run.py`

The calibration page displays MJPEG streams after connecting to PiTrac. The
publisher must bind the configured `stream_port` and send multipart messages
containing the topic (`stream1` or `stream2`) followed by a serialized
`CameraFrameMsg`. Camera 0 displays `stream1`; camera 1 displays `stream2`.
New viewers receive the next published frame; frames are not cached.