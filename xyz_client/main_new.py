from flask import Flask, render_template, request, jsonify, redirect, send_from_directory
from flask_cors import CORS
import time
import os
from opcua import Client, ua
import time
from werkzeug.utils import secure_filename
import pandas
from gevent.pywsgi import WSGIServer

UPLOAD_FOLDER = './uploads'

app = Flask(__name__)
CORS(app)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

client = None
connected = False
x_p = None
y_p = None
z_p = None
x_e = None
y_e = None
z_e = None
x_v = None
y_v = None
z_v = None
x_a = None
y_a = None
z_a = None
selected_file = ''
stop_process = False


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/connect')
def connect_to_xyz():
    """ Try to connect with the robot """
    global x_p, y_p, z_p, x_e, y_e, z_e, x_v, y_v, z_v, x_a, y_a, z_a, connected, client
    if (not connected):
        try:
            # Connect to the external client
            IP = 'opc.tcp://169.254.45.100:4840'
            client = Client(IP)
            client.connect()
            # Wait for a while
            time.sleep(2)
            global_variables = client.get_objects_node().get_child([
                '0:Server',
                '4:CPX-E-CEC-C1',
                '3:Resources',
                '4:Application',
                '3:GlobalVars',
                '4:GVL'
            ])
            x_p = global_variables.get_child(
                '4:TargetPosition'
            ).get_child('4:X')
            y_p = global_variables.get_child(
                '4:TargetPosition'
            ).get_child('4:Y')
            z_p = global_variables.get_child(
                '4:TargetPosition'
            ).get_child('4:Z')
            x_e = global_variables.get_child(
                '4:ActualPosition'
            ).get_child('4:X')
            y_e = global_variables.get_child(
                '4:ActualPosition'
            ).get_child('4:Y')
            z_e = global_variables.get_child(
                '4:ActualPosition'
            ).get_child('4:Z')
            x_v = global_variables.get_child(
                '4:DesiredVelocity'
            ).get_child('4:X')
            y_v = global_variables.get_child(
                '4:DesiredVelocity'
            ).get_child('4:Y')
            z_v = global_variables.get_child(
                '4:DesiredVelocity'
            ).get_child('4:Z')
            x_a = global_variables.get_child(
                '4:DesiredAcceleration'
            ).get_child('4:X')
            y_a = global_variables.get_child(
                '4:DesiredAcceleration'
            ).get_child('4:Y')
            z_a = global_variables.get_child(
                '4:DesiredAcceleration'
            ).get_child('4:X')
            soft_panic = global_variables.get_child('4:swPanicBtn')
            # Valves
            output_1 = global_variables.get_child('4:DO_0')
            output_2 = global_variables.get_child('4:DO_1')
            # Final configuration
            connected = True
            x_v.set_value(ua.Variant(1000, ua.VariantType.Float))
            y_v.set_value(ua.Variant(1000, ua.VariantType.Float))
            z_v.set_value(ua.Variant(1000, ua.VariantType.Float))
            x_a.set_value(ua.Variant(500, ua.VariantType.Float))
            y_a.set_value(ua.Variant(500, ua.VariantType.Float))
            z_a.set_value(ua.Variant(500, ua.VariantType.Float))
            x_p.set_value(ua.Variant(5.0, ua.VariantType.Float))
            y_p.set_value(ua.Variant(5.0, ua.VariantType.Float))
            z_p.set_value(ua.Variant(400.0, ua.VariantType.Float))
            return 'connected'
        except:
            return 'connection_failed'
    return 'already_connected'


@app.route('/disconnect')
def disconnect_from_xyz():
    """ Disconnect from robot """
    global client, connected
    print(client, connected)
    if ((client != None) and connected):
        connected = False
        time.sleep(2)
        try:
            client.disconnect()
        except:
            pass
        return 'disconnected'
    return 'disconenction_failure'


@app.route('/start')
def start_moving():
    global x_p, y_p, z_p, x_e, y_e, z_e, x_v, y_v, z_v, x_a, y_a, z_a, connected, selected_file, stop_process
    points = []
    # Parse data with .txt format
    if (selected_file != ''):
        with open(selected_file) as f:
            lines = f.readlines()
            points = lines
    else:
        fnames = os.listdir('./uploads')
        if (len(fnames) > 0):
            selected_file = './uploads/' + str(fnames[0])
            with open(selected_file) as f:
                lines = f.readlines()
                points = lines
    if (connected):
        for point in points:
            if (stop_process):
                break
            coordinates = point.split(',')
            while ((int(x_e.get_value()) != int(coordinates[1])) and (int(y_e.get_value()) != int(coordinates[2])) and (int(z_e.get_value()) != int(coordinates[3]))):
                time.sleep(0.1)
                print(
                    int(x_e.get_value()), int(coordinates[1]),
                    int(y_e.get_value()), int(coordinates[2]),
                    int(z_e.get_value()), int(coordinates[3])
                )
                try:
                    x_p.set_value(ua.Variant(
                        float(coordinates[1]), ua.VariantType.Float))
                    y_p.set_value(ua.Variant(
                        float(coordinates[2]), ua.VariantType.Float))
                    z_p.set_value(ua.Variant(
                        float(coordinates[3]), ua.VariantType.Float))
                    # Velocity
                    x_v.set_value(ua.Variant(
                        float(coordinates[4]), ua.VariantType.Float))
                    y_v.set_value(ua.Variant(
                        float(coordinates[4]), ua.VariantType.Float))
                    z_v.set_value(ua.Variant(
                        float(coordinates[4]), ua.VariantType.Float))
                    # Acceleration
                    x_a.set_value(ua.Variant(
                        float(coordinates[5]), ua.VariantType.Float))
                    y_a.set_value(ua.Variant(
                        float(coordinates[5]), ua.VariantType.Float))
                    z_a.set_value(ua.Variant(
                        float(coordinates[5]), ua.VariantType.Float))
                except:
                    pass
    stop_process = True
    print('You pressed start moving')
    return 'start_moving'


@app.route('/stop')
def stop_moving():
    global stop_process
    if (stop_process):
        stop_process = False
    else:
        stop_process = True
    return 'stopped'


@app.route('/start_pandas')
def start_moving_pandas():
    global x_p, y_p, z_p, x_e, y_e, z_e, x_v, y_v, z_v, x_a, y_a, z_a, connected, selected_file
    points = pandas.DataFrame()
    # Parse data with .csv format
    if (selected_file != ''):
        # Set column index the frist column and header the first row
        points = pandas.read_csv(selected_file, index_col=0, header=0)
    else:
        fnames = os.listdir('./uploads')
        if (len(fnames) > 0):
            selected_file = './uploads/' + str(fnames[0])
            # Set column index the frist column and header the first row
            points = pandas.read_csv(selected_file, index_col=0, header=0)
    if (connected):
        for (idx, point) in points.iterrows():
            x = point.loc['x']
            y = point.loc['y']
            z = point.loc['z']
            velocity = point.loc['velocity']
            acceleration = point.loc['acceleration']
            # Velocity
            x_v.set_value(ua.Variant(
                float(velocity), ua.VariantType.Float))
            y_v.set_value(ua.Variant(
                float(velocity), ua.VariantType.Float))
            z_v.set_value(ua.Variant(
                float(velocity), ua.VariantType.Float))
            # Acceleration
            x_a.set_value(ua.Variant(
                float(acceleration), ua.VariantType.Float))
            y_a.set_value(ua.Variant(
                float(acceleration), ua.VariantType.Float))
            z_a.set_value(ua.Variant(
                float(acceleration), ua.VariantType.Float))
            while ((int(x_e.get_value()) != int(x)) and (int(y_e.get_value()) != int(y)) and (int(z_e.get_value()) != int(z))):
                time.sleep(0.1)
                try:
                    x_p.set_value(ua.Variant(
                        float(x), ua.VariantType.Float))
                    y_p.set_value(ua.Variant(
                        float(y), ua.VariantType.Float))
                    z_p.set_value(ua.Variant(
                        float(z), ua.VariantType.Float))
                except:
                    pass
            # Capture timestamp
            ts = time.time()
            # Update values
            points.loc[idx, 'timestamp'] = ts
            points.loc[idx, 'status'] = 1
        points.to_csv(selected_file)
    return 'start_moving'


@app.route('/homing')
def go_home():
    global x_p, y_p, z_p, x_e, y_e, z_e, x_v, y_v, z_v, x_a, y_a, z_a, connected
    # Move to home
    if (connected):
        x_v.set_value(ua.Variant(1000, ua.VariantType.Float))
        y_v.set_value(ua.Variant(1000, ua.VariantType.Float))
        z_v.set_value(ua.Variant(1000, ua.VariantType.Float))
        x_a.set_value(ua.Variant(500, ua.VariantType.Float))
        y_a.set_value(ua.Variant(500, ua.VariantType.Float))
        z_a.set_value(ua.Variant(500, ua.VariantType.Float))
        x_p.set_value(ua.Variant(5.0, ua.VariantType.Float))
        y_p.set_value(ua.Variant(5.0, ua.VariantType.Float))
        z_p.set_value(ua.Variant(400.0, ua.VariantType.Float))
        print('You pressed homing')
        return 'homing'
    else:
        return 'homing_failed'


@app.route('/update_ui')
def update_ui():
    """ Get values """
    global x_p, y_p, z_p, x_e, y_e, z_e, x_v, y_v, z_v, x_a, y_a, z_a
    try:
        results = {
            'v0': x_p.get_value(),
            'v1': y_p.get_value(),
            'v2': z_p.get_value(),
            'v3': x_e.get_value(),
            'v4': y_e.get_value(),
            'v5': z_e.get_value(),
            'v6': x_v.get_value(),
            'v7': y_v.get_value(),
            'v8': z_v.get_value(),
            'v9': x_a.get_value(),
            'v10': y_a.get_value(),
            'v11': z_a.get_value()
        }
        return jsonify(results)
    except:
        results = {}
        return jsonify(results)


def allowed_file(_):
    return '.csv'


@app.route('/', methods=['GET', 'POST'])
def upload_file():
    global selected_file
    if request.method == 'POST':
        # Check if the post request has the file part
        if 'file' not in request.files:
            return redirect(request.url)
        file = request.files['file']
        # If the user does not select a file, the browser submits an empty file without a filename
        if file.filename == '':
            return redirect(request.url)
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            points_file = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            selected_file = points_file
            return redirect(request.url)
    return redirect(request.url)


@app.route('/uploads/<name>')
def download_file(name):
    return send_from_directory(app.config['UPLOAD_FOLDER'], name)


app.add_url_rule(
    '/uploads/<name>', endpoint="download_file", build_only=True
)


@app.route('/read_points')
def read_points():
    """ Read file with points """
    global selected_file
    if (selected_file != ''):
        try:
            with open(selected_file) as f:
                lines = f.readlines()
                print(lines)
                return jsonify(lines)
        except:
            selected_file = ''
            return ''
    else:
        # Get first file if the is no selected file
        fnames = os.listdir('./uploads')
        print(fnames)
        if (len(fnames) > 0):
            selected_file = './uploads/' + str(fnames[0])
            with open(selected_file) as f:
                lines = f.readlines()
                print(lines)
                return jsonify(lines)
    return ''


@app.route('/read_points_csv')
def read_points_csv():
    """ Read file with points """
    global selected_file
    if (selected_file != ''):
        try:
            df = pandas.read_csv(selected_file)
            return df.to_json(orient='records')
        except:
            selected_file = ''
            return ''
    else:
        # Get first file if the is no selected file
        fnames = os.listdir('./uploads')
        print(fnames)
        if (len(fnames) > 0):
            selected_file = './uploads/' + str(fnames[0])
            print(selected_file)
            df = pandas.read_csv(selected_file)
            return df.to_json(orient='records')
    return ''


@app.route('/download_report')
def download():
    global selected_file
    if (selected_file != ''):
        file = selected_file.replace(UPLOAD_FOLDER + '/', '')
        return send_from_directory(directory=UPLOAD_FOLDER, path=file)
    else:
        return 'no_file'


if __name__ == '__main__':
    try:
        # app.run(host='139.91.61.190', debug=True)
        # app.run(ssl_context=('cert.pem', 'key.pem'))
        # app.run(debug=True)
        http_server = WSGIServer(('localhost', 5000), app)
        http_server.serve_forever()
    except:
        print('Something went wrong')
