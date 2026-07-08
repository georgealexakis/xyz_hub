import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import messagebox
from opcua import Client, ua
import math
import subprocess
import time
import threading
from robot_interface import RobotInterface


class XYZApp(ttk.Window):
    # Global variables
    IP = 'opc.tcp://169.254.45.100:4840'
    client = None
    connected = False
    running = True
    move_x_counter = 0
    move_y_counter = 0
    panic_state = False
    is_moving_scanner = False
    mode = 0
    # Init vars
    new_x = 5
    new_y = 5
    new_z = 20
    x = 5
    y = 5
    z = 20
    xyz = '(0.0, 0.0, 0.0)'
    # Icons of the buttons
    photos = []
    imgs = [
        './icons/plugin-w.png',
        './icons/plugout-w.png',
        './icons/go-w.png',
        './icons/home-w.png',
        './icons/path1-w.png',
        './icons/path1-w.png',
        './icons/path2-w.png',
        './icons/path2-w.png',
        './icons/scan-w.png'
    ]
    # Robot limits for global usage
    # lower_limit = 5
    # x_upper_limit = 1900
    # y_upper_limit = 1750
    # z_lower_limit = 20
    # z_upper_limit = 400
    # Velocity and acceleration
    # x_vel = 100
    # y_vel = 100
    # z_vel = 100
    # x_acc = 900
    # y_acc = 900
    # z_acc = 900
    # Robot limits for hyperspectral
    lower_limit = 5
    x_upper_limit = 1700
    y_upper_limit = 1750
    z_lower_limit = 20
    z_upper_limit = 200
    # Velocity and acceleration
    x_vel = 100
    y_vel = 100
    z_vel = 100
    x_acc = 300
    y_acc = 300
    z_acc = 300
    # Valves init variables
    valves = [0, 0]
    # Patterns points to be scanned
    points = [[600.0, 5.0, 20.0], [600.0, 1000.0, 20.0]]
    # Robot scanner sync
    robot_sync = False
    init_scanning = False
    # IPs & PORTs for transmiter and receiver
    ROBOT_IP = ['127.0.0.1', '127.0.0.1']
    ROBOT_PORT = [5006, 5005]

    def __init__(self):
        super().__init__(title='XYZ App', themename='superhero')
        print('XYZ App started')
        # Start main thread of UI
        self.ui_renderer()
        # Init Hyperspectral App software
        self.robot = RobotInterface(
            self.ROBOT_IP[0], self.ROBOT_PORT[0], self.ROBOT_IP[1], self.ROBOT_PORT[1])
        # Start secondary thread of data processing
        cmd_thread = threading.Thread(
            target=lambda: self.send_xyz_commands(),
            daemon=True
        )
        cmd_thread.start()

    def __del__(self):
        print('XYZ App stopped')

    def on_closing(self):
        """ Prepare to close everything """
        if messagebox.askokcancel('Quit', 'Do you want to quit? It will take a few seconds to terminate everything!'):
            self.running = False
            if ((self.client != None) and self.connected):
                self.connected = False
                time.sleep(2)
                try:
                    self.client.disconnect()
                except:
                    pass
            self.destroy()
            self.__del__()

    def ui_renderer(self):
        """ Display UI """
        self.protocol('WM_DELETE_WINDOW', self.on_closing)
        self.state('zoomed')
        # Main dashboard
        main_frame = ttk.Labelframe(text='XYZ Axes', padding=(0, 0, 50, 0))
        main_frame.pack(side=LEFT, fill=BOTH, padx=5, pady=10)
        # X axis
        self.x_scl_val = ttk.StringVar(value='x: 5')
        self.x_scl = ttk.Scale(main_frame, from_=self.lower_limit, to=self.x_upper_limit,
                               value=0, orient='vertical', length=400, command=self.move_x)
        self.x_scl.pack(side=LEFT, fill=BOTH, padx=10, pady=20)
        x_lbl = ttk.Label(master=main_frame,
                          textvariable=self.x_scl_val, width=6)
        x_lbl.pack(side=LEFT)
        # Y axis
        self.y_scl_val = ttk.StringVar(value='y: 5')
        self.y_scl = ttk.Scale(main_frame, from_=self.lower_limit,
                               to=self.y_upper_limit, value=0, length=400, command=self.move_y)
        self.y_scl.pack(side=TOP, fill=BOTH, padx=10, pady=10)
        y_lbl = ttk.Label(master=main_frame, textvariable=self.y_scl_val)
        y_lbl.pack(side=TOP)
        # Z axis
        self.z_meter = ttk.Meter(master=main_frame, stripethickness=5, metersize=self.z_upper_limit, metertype='semi',
                                 amountused=self.z_upper_limit, amounttotal=self.z_upper_limit + 10, subtext='z axis', bootstyle=INFO, interactive=True)
        self.z_meter.pack(side=TOP, fill=BOTH, padx=10, pady=100)
        # Valves
        air_cb_0 = ttk.Checkbutton(master=main_frame, text='Air valve 1', offvalue=0, onvalue=1, bootstyle=(
            INFO, ROUND, TOGGLE), command=self.trigger_v1)
        air_cb_0.pack(side=LEFT, fill=Y, pady=10)
        air_cb_1 = ttk.Checkbutton(master=main_frame, text='Air valve 2', offvalue=0, onvalue=1, bootstyle=(
            INFO, ROUND, TOGGLE), command=self.trigger_v2)
        air_cb_1.pack(side=RIGHT, fill=Y, padx=20, pady=10)
        # Controls panel
        controls_frame = ttk.Labelframe(text='Controls')
        controls_frame.pack(side=TOP, fill=BOTH, padx=10, pady=10)
        # Set column configuration
        controls_frame.columnconfigure(0, weight=1)
        controls_frame.columnconfigure(1, weight=1)
        controls_frame.columnconfigure(2, weight=1)
        controls_frame.columnconfigure(3, weight=1)
        for img in self.imgs:
            self.photos.append(ttk.PhotoImage(file=img))
        bc1 = ttk.Button(controls_frame, image=self.photos[0], compound=LEFT, text='Connect', bootstyle=INFO,
                         command=lambda: threading.Thread(target=lambda: self.connect_to_xyz(False), daemon=True).start())
        bc1.grid(column=0, row=0, sticky=NSEW, padx=5, pady=5)
        bc2 = ttk.Button(controls_frame, image=self.photos[1], compound=LEFT, text='Disconnect', bootstyle=DANGER,
                         command=lambda: threading.Thread(target=lambda: self.disconnect_from_xyz(), daemon=True).start())
        bc2.grid(column=1, row=0, sticky=NSEW, padx=5, pady=5)
        bc3 = ttk.Button(controls_frame, image=self.photos[2], compound=LEFT, text='Set', bootstyle=SUCCESS,
                         command=lambda: threading.Thread(target=lambda: self.set_coordinates(), daemon=True).start())
        bc3.grid(column=2, row=0, sticky=NSEW, padx=5, pady=5)
        bc4 = ttk.Button(controls_frame, image=self.photos[3], compound=LEFT, text='Home', bootstyle=WARNING,
                         command=lambda: threading.Thread(target=lambda: self.go_home(), daemon=True).start())
        bc4.grid(column=3, row=0, sticky=NSEW, padx=5, pady=5)
        # Content for patterns
        bp1 = ttk.Button(controls_frame, image=self.photos[4], compound=LEFT, text='Pattern 1', bootstyle=SECONDARY,
                         command=lambda: threading.Thread(target=lambda: self.start_pattern(0), daemon=True).start())
        bp1.grid(column=0, row=1, sticky=NSEW, padx=5, pady=5)
        bp2 = ttk.Button(controls_frame, image=self.photos[5], compound=LEFT,  text='Pattern 2', bootstyle=SECONDARY,
                         command=lambda: threading.Thread(target=lambda: self.start_pattern(1), daemon=True).start())
        bp2.grid(column=1, row=1, sticky=NSEW, padx=5, pady=5)
        bp3 = ttk.Button(controls_frame, image=self.photos[6], compound=LEFT, text='Pattern 3', bootstyle=SECONDARY,
                         command=lambda: threading.Thread(target=lambda: self.start_pattern(2), daemon=True).start())
        bp3.grid(column=2, row=1, sticky=NSEW, padx=5, pady=5)
        bp4 = ttk.Button(controls_frame, image=self.photos[7], compound=LEFT, text='Pattern 4', bootstyle=SECONDARY,
                         command=lambda: threading.Thread(target=lambda: self.start_pattern(4), daemon=True).start())
        bp4.grid(column=3, row=1, sticky=NSEW, padx=5, pady=5)
        # Progress bar for the tasks
        self.task_progress = ttk.Progressbar(
            master=self, bootstyle='success', value=0)
        self.task_progress.pack(side=TOP, fill=BOTH, padx=10, pady=10)
        # Panic button
        panic = ttk.Button(master=self, compound=LEFT,
                           text='Panic Button', bootstyle=DANGER, padding=(10, 10, 10, 10),
                           command=lambda: threading.Thread(target=lambda: self.trigger_panic(), daemon=True).start())
        panic.pack(side=TOP, fill=BOTH, padx=10, pady=10)
        # Scan buttons
        scan_frame = ttk.Labelframe(text='Scan Controls')
        scan_frame.pack(side=TOP, fill=BOTH, padx=10, pady=10)
        # Set column configuration
        scan_frame.columnconfigure(0, weight=1)
        scan_frame.columnconfigure(1, weight=1)
        scan_frame.columnconfigure(2, weight=1)
        scan_frame.columnconfigure(3, weight=1)
        scan_1 = ttk.Button(master=scan_frame, image=self.photos[8], compound=LEFT,
                            text='Scan Pattern 1', bootstyle=DANGER, padding=(10, 10, 10, 10),
                            command=lambda: threading.Thread(target=lambda: self.scan_area(0), daemon=True).start())
        scan_1.grid(column=0, row=0, sticky=NSEW, padx=5, pady=5)
        scan_2 = ttk.Button(master=scan_frame, image=self.photos[8], compound=LEFT,
                            text='Scan Hyperspectral', bootstyle=DANGER, padding=(10, 10, 10, 10),
                            command=lambda: threading.Thread(target=lambda: self.scan_area(1), daemon=True).start())
        scan_2.grid(column=1, row=0, sticky=NSEW, padx=5, pady=5)
        scan_3 = ttk.Button(master=scan_frame, image=self.photos[8], compound=LEFT,
                            text='Init Scan', bootstyle=DANGER, padding=(10, 10, 10, 10),
                            command=lambda: self.scan_area(2))
        scan_3.grid(column=2, row=0, sticky=NSEW, padx=5, pady=5)
        self.scan_4 = ttk.Button(master=scan_frame, image=self.photos[8], compound=LEFT,
                                 text='Start Socket', bootstyle=DANGER, padding=(10, 10, 10, 10),
                                 command=lambda: self.scan_area(3))
        self.scan_4.grid(column=3, row=0, sticky=NSEW, padx=5, pady=5)
        # Information panel
        info_frame = ttk.Labelframe(text='Dashboard')
        info_frame.pack(side=TOP, fill=BOTH, padx=10, pady=10)
        # Configure the grid
        info_frame.columnconfigure(0, weight=1)
        info_frame.columnconfigure(1, weight=2)
        # Content 0
        self.conns_var = ttk.StringVar(self, 'Disconnected')
        lbl_d0 = ttk.Label(master=info_frame, text='Connection Status:')
        lbl_d0.grid(column=0, row=0, sticky=W, padx=5, pady=5)
        lbl_dc0 = ttk.Label(master=info_frame, textvariable=self.conns_var)
        lbl_dc0.grid(column=1, row=0, sticky=E, padx=5, pady=5)
        # Content 1
        self.mov_var = ttk.StringVar(self, 'No movement')
        lbl_d1 = ttk.Label(master=info_frame, text='Movement Status:')
        lbl_d1.grid(column=0, row=1, sticky=W, padx=5, pady=5)
        lbl_dc1 = ttk.Label(master=info_frame, textvariable=self.mov_var)
        lbl_dc1.grid(column=1, row=1, sticky=E, padx=5, pady=5)
        # Content 2
        self.act_var = ttk.StringVar(self, 'No action')
        lbl_d2 = ttk.Label(master=info_frame, text='Action:')
        lbl_d2.grid(column=0, row=2, sticky=W, padx=5, pady=5)
        lbl_dc2 = ttk.Label(master=info_frame, textvariable=self.act_var)
        lbl_dc2.grid(column=1, row=2, sticky=E, padx=5, pady=5)
        # Content 3
        self.ip_var = ttk.StringVar(self, self.IP)
        lbl_d3 = ttk.Label(master=info_frame, text='IP:')
        lbl_d3.grid(column=0, row=3, sticky=W, padx=5, pady=5)
        lbl_dc3 = ttk.Label(master=info_frame, textvariable=self.ip_var)
        lbl_dc3.grid(column=1, row=3, sticky=E, padx=5, pady=5)
        # Content 4
        self.ginfo_var = ttk.StringVar(self, '...')
        lbl_dc4 = ttk.Label(master=info_frame, textvariable=self.ginfo_var)
        lbl_dc4.grid(columnspan=1, row=4, sticky=W, padx=5, pady=5)
        # Content 5
        self.air_cb_m_var = ttk.StringVar(self, 'Autonomous')
        self.air_cb_m = ttk.Checkbutton(master=info_frame, textvariable=self.air_cb_m_var, offvalue=0, onvalue=1, bootstyle=(
            INFO, ROUND, TOGGLE), command=self.change_mode)
        self.air_cb_m.grid(column=0, row=5, sticky=W, padx=5, pady=5)

        def check_wifi_connection():
            """ Check wifi connection to the predefined robot router """
            wifi = subprocess.check_output(
                ['netsh', 'WLAN', 'show', 'interfaces'])
            data = wifi.decode('utf-8')
            if 'xyz_robot' in data:
                self.ginfo_var.set(
                    'Wi-Fi connected to network with SSID: xyz_robot')
            else:
                self.ginfo_var.set(
                    'not connected to network with SSID: xyz_robot')
            info_frame.after(5000, check_wifi_connection)
        check_wifi_connection()

        # Information panel
        robot_frame = ttk.Labelframe(text='Robot')
        robot_frame.pack(side=TOP, fill=BOTH, padx=10, pady=10)
        # Configure the grid
        robot_frame.columnconfigure(0, weight=1)
        robot_frame.columnconfigure(1, weight=2)
        # Content 0
        self.cid_var = ttk.StringVar(self, '...')
        lbl_r0 = ttk.Label(master=robot_frame, text='Command ID:')
        lbl_r0.grid(column=0, row=0, sticky=W, padx=5, pady=5)
        lbl_rc0 = ttk.Label(master=robot_frame, textvariable=self.cid_var)
        lbl_rc0.grid(column=1, row=0, sticky=E, padx=5, pady=5)
        # Content 1
        self.x_var = ttk.StringVar(self, '...')
        lbl_r1 = ttk.Label(master=robot_frame, text='X:')
        lbl_r1.grid(column=0, row=1, sticky=W, padx=5, pady=5)
        lbl_rc1 = ttk.Label(master=robot_frame, textvariable=self.x_var)
        lbl_rc1.grid(column=1, row=1, sticky=E, padx=5, pady=5)
        # Content 2
        self.y_var = ttk.StringVar(self, '...')
        lbl_r2 = ttk.Label(master=robot_frame, text='Y:')
        lbl_r2.grid(column=0, row=2, sticky=W, padx=5, pady=5)
        lbl_rc2 = ttk.Label(master=robot_frame, textvariable=self.y_var)
        lbl_rc2.grid(column=1, row=2, sticky=E, padx=5, pady=5)
        # Content 3
        self.z_var = ttk.StringVar(self, '...')
        lbl_r3 = ttk.Label(master=robot_frame, text='Z:')
        lbl_r3.grid(column=0, row=3, sticky=W, padx=5, pady=5)
        lbl_rc3 = ttk.Label(master=robot_frame, textvariable=self.z_var)
        lbl_rc3.grid(column=1, row=3, sticky=E, padx=5, pady=5)
        # Content 4
        self.v1_var = ttk.StringVar(self, 'OFF')
        lbl_r4 = ttk.Label(master=robot_frame, text='Valve 1:')
        lbl_r4.grid(column=0, row=4, sticky=W, padx=5, pady=5)
        lbl_rc4 = ttk.Label(master=robot_frame, textvariable=self.v1_var)
        lbl_rc4.grid(column=1, row=4, sticky=E, padx=5, pady=5)
        # Content 5
        self.v2_var = ttk.StringVar(self, 'OFF')
        lbl_r5 = ttk.Label(master=robot_frame, text='Valve 2:')
        lbl_r5.grid(column=0, row=5, sticky=W, padx=5, pady=5)
        lbl_rc5 = ttk.Label(master=robot_frame, textvariable=self.v2_var)
        lbl_rc5.grid(column=1, row=5, sticky=E, padx=5, pady=5)
        # X set
        self.xs_var = ttk.StringVar(self, self.x)
        lbl_r6 = ttk.Label(master=robot_frame, text='X Set:')
        lbl_r6.grid(column=0, row=6, sticky=W, padx=5, pady=5)
        en_6 = ttk.Entry(master=robot_frame, textvariable=self.xs_var)
        en_6.grid(column=1, row=6, sticky=E, padx=5, pady=1)
        # Y set
        self.ys_var = ttk.StringVar(self, self.y)
        lbl_r7 = ttk.Label(master=robot_frame, text='Y Set:')
        lbl_r7.grid(column=0, row=7, sticky=W, padx=5, pady=5)
        en_7 = ttk.Entry(master=robot_frame, textvariable=self.ys_var)
        en_7.grid(column=1, row=7, sticky=E, padx=5, pady=2)
        # Z set
        self.zs_var = ttk.StringVar(self, self.z)
        lbl_r8 = ttk.Label(master=robot_frame, text='Z Set:')
        lbl_r8.grid(column=0, row=8, sticky=W, padx=5, pady=5)
        en_8 = ttk.Entry(master=robot_frame, textvariable=self.zs_var)
        en_8.grid(column=1, row=8, sticky=E, padx=5, pady=2)
        # Display the encoder position
        self.xyz_var = ttk.StringVar(self, self.xyz)
        lbl_r9 = ttk.Label(master=robot_frame, text='xyz:')
        lbl_r9.grid(column=0, row=9, sticky=W, padx=5, pady=5)
        en_9 = ttk.Label(master=robot_frame, textvariable=self.xyz_var)
        en_9.grid(column=1, row=9, sticky=E, padx=5, pady=2)
        # Velocity and acceleration panel
        vacc_frame = ttk.Labelframe(text='Velocity & Acceleration')
        vacc_frame.pack(side=TOP, fill=BOTH, padx=10, pady=10)
        vacc_frame.columnconfigure(1, weight=1)
        vacc_frame.columnconfigure(2, weight=1)
        vacc_frame.columnconfigure(3, weight=1)
        # Velocity set
        self.xvel_var = ttk.DoubleVar(self, 0.0)
        self.yvel_var = ttk.DoubleVar(self, 0.0)
        self.zvel_var = ttk.DoubleVar(self, 0.0)
        lbl_vs = ttk.Label(master=vacc_frame, text='X, Y, Z velocity:')
        lbl_vs.grid(column=0, row=0, sticky=W, padx=5, pady=5)
        en_xv = ttk.Entry(master=vacc_frame, textvariable=self.xvel_var)
        en_xv.grid(column=1, row=0, sticky=NSEW, padx=5, pady=5)
        en_yv = ttk.Entry(master=vacc_frame, textvariable=self.yvel_var)
        en_yv.grid(column=2, row=0, sticky=NSEW, padx=5, pady=5)
        en_zv = ttk.Entry(master=vacc_frame, textvariable=self.zvel_var)
        en_zv.grid(column=3, row=0, sticky=NSEW, padx=5, pady=5)
        btn_vel = ttk.Button(
            master=vacc_frame,
            compound=LEFT,
            text='Set',
            bootstyle=SUCCESS,
            command=lambda: threading.Thread(
                target=lambda: self.set_velocity(), daemon=True).start()
        )
        btn_vel.grid(column=4, row=0, sticky=NSEW, padx=5, pady=5)
        # Acceleration set
        self.xacc_var = ttk.DoubleVar(self, 0.0)
        self.yacc_var = ttk.DoubleVar(self, 0.0)
        self.zacc_var = ttk.DoubleVar(self, 0.0)
        lbl_as = ttk.Label(master=vacc_frame, text='X, Y, Z acceleration:')
        lbl_as.grid(column=0, row=1, sticky=W, padx=5, pady=5)
        en_xa = ttk.Entry(master=vacc_frame, textvariable=self.xacc_var)
        en_xa.grid(column=1, row=1, sticky=NSEW, padx=5, pady=5)
        en_ya = ttk.Entry(master=vacc_frame, textvariable=self.yacc_var)
        en_ya.grid(column=2, row=1, sticky=NSEW, padx=5, pady=5)
        en_za = ttk.Entry(master=vacc_frame, textvariable=self.zacc_var)
        en_za.grid(column=3, row=1, sticky=NSEW, padx=5, pady=5)
        btn_acc = ttk.Button(
            master=vacc_frame,
            compound=LEFT,
            text='Set',
            bootstyle=SUCCESS,
            command=lambda: threading.Thread(
                target=lambda: self.set_acceleration(), daemon=True).start()
        )
        btn_acc.grid(column=4, row=1, sticky=NSEW, padx=5, pady=5)

    def set_velocity(self):
        """ Set desired velocity of the robot (Remember that this is the desired velocity.) """
        if (self.connected):
            try:
                self.x_velocity.set_value(
                    ua.Variant(self.xvel_var.get(), ua.VariantType.Float)
                )
                self.y_velocity.set_value(
                    ua.Variant(self.yvel_var.get(), ua.VariantType.Float)
                )
                self.z_velocity.set_value(
                    ua.Variant(self.zvel_var.get(), ua.VariantType.Float)
                )
            except:
                pass

    def set_acceleration(self):
        """ Set acceleration of the robot """
        if (self.connected):
            try:
                self.x_acceleration.set_value(
                    ua.Variant(self.xacc_var.get(), ua.VariantType.Float)
                )
                self.y_acceleration.set_value(
                    ua.Variant(self.yacc_var.get(), ua.VariantType.Float)
                )
                self.z_acceleration.set_value(
                    ua.Variant(self.zacc_var.get(), ua.VariantType.Float)
                )
            except:
                pass

    def trigger_panic(self):
        """ Trigger panic button to stop movement """
        if (not self.panic_state):
            # Activate panic state
            self.panic_state = True
            self.soft_panic.set_value(ua.Variant(
                self.panic_state, ua.VariantType.Boolean))
        else:
            # Deactivate panic state
            self.panic_state = False
            self.soft_panic.set_value(ua.Variant(
                self.panic_state, ua.VariantType.Boolean))

    def send_xyz_commands(self):
        """ Send commands to the robot when is connected with specific rate """
        cmd_id = 0
        step = 0
        while (self.running):
            try:
                if (self.connected):
                    try:
                        if (self.robot_sync and (not self.init_scanning)):
                            if (math.isclose(float(self.x_encoder.get_value()), float(self.points[0][0]), abs_tol=0.009) and math.isclose(float(self.y_encoder.get_value()), float(self.points[0][1]), abs_tol=0.009) and math.isclose(float(self.z_encoder.get_value()), float(self.points[0][2]), abs_tol=0.009)):
                                if (self.robot.get_status()):
                                    self.robot.send_data('ready')
                                    self.init_scanning = True
                                    print('ready')
                    except:
                        pass
                    if (self.is_moving_scanner):
                        # Move it and sync the step
                        step = self.move_with_encoders(self.points, step)
                    else:
                        step = 0
                    # Get z value and set limits
                    try:
                        # print(self.new_z)
                        if (self.mode == 1):
                            self.new_z = self.z_meter.amountusedvar.get()
                        if (self.new_z <= self.z_lower_limit):
                            self.new_z = self.z_lower_limit
                            self.z_meter.amountusedvar.set(self.z_lower_limit)
                        elif (self.new_z >= self.z_upper_limit):
                            self.new_z = self.z_upper_limit
                            self.z_meter.amountusedvar.set(self.z_upper_limit)
                    except:
                        pass
                    # Get X, Y, Z
                    if ((self.new_x != self.x) and (self.new_y != self.y) and (self.new_z != self.z)):
                        try:
                            self.x_position.set_value(ua.Variant(
                                self.new_x, ua.VariantType.Float))
                            self.y_position.set_value(ua.Variant(
                                self.new_y, ua.VariantType.Float))
                            self.z_position.set_value(ua.Variant(
                                self.new_z, ua.VariantType.Float))
                        except:
                            pass
                        # Set new values
                        self.x = self.new_x
                        self.y = self.new_y
                        self.z = self.new_z
                        self.x_var.set(str(self.x))
                        self.y_var.set(str(self.y))
                        self.z_var.set(str(self.z))
                        cmd_id = cmd_id + 1
                    else:
                        if ((self.new_x != self.x)):
                            try:
                                self.x_position.set_value(
                                    ua.Variant(self.new_x, ua.VariantType.Float))
                            except:
                                pass
                            # Set new values
                            self.x = self.new_x
                            self.x_var.set(str(self.x))
                            cmd_id = cmd_id + 1
                        if ((self.new_y != self.y)):
                            try:
                                self.y_position.set_value(
                                    ua.Variant(self.new_y, ua.VariantType.Float))
                            except:
                                pass
                            # Set new values
                            self.y = self.new_y
                            self.y_var.set(str(self.y))
                            cmd_id = cmd_id + 1
                        if ((self.new_z != self.z)):
                            try:
                                self.z_position.set_value(
                                    ua.Variant(self.new_z, ua.VariantType.Float))
                            except:
                                pass
                            self.z = self.new_z
                            self.z_var.set(str(self.z))
                            cmd_id = cmd_id + 1
                    # Check axis for the current position
                    try:
                        if ((self.x_position.get_value() == 0) and (self.move_x_counter > 0)):
                            try:
                                self.x_position.set_value(
                                    ua.Variant(self.x, ua.VariantType.Float))
                                self.move_x_counter = 0
                            except:
                                pass
                        if ((self.y_position.get_value() == 0) and (self.move_y_counter > 0)):
                            try:
                                self.y_position.set_value(
                                    ua.Variant(self.y, ua.VariantType.Float))
                                self.move_y_counter = 0
                            except:
                                pass
                    except:
                        self.reconnect_tp_xyz()
                    # Get encoder values
                    try:
                        # Update UI
                        if (self.mode == 0):
                            self.x_scl.set(round(self.x_encoder.get_value()))
                            self.y_scl.set(round(self.y_encoder.get_value()))
                            self.z_meter.amountusedvar.set(
                                round(self.z_encoder.get_value()))
                        # Update text UI
                        self.xyz_var.set('(' + str(self.x_encoder.get_value()) + ', ' + str(
                            self.y_encoder.get_value()) + ', ' + str(self.z_encoder.get_value()) + ')')
                    except:
                        pass
                    # Send commands per 0.1 seconds
                    try:
                        self.cid_var.set(str(cmd_id))
                    except:
                        pass
                    time.sleep(0.1)
                else:
                    # Wait until the connection
                    time.sleep(2)
            except:
                self.reconnect_tp_xyz()

    def reconnect_tp_xyz(self):
        # Reconnect to the server avoiding home
        print('Reconnecting...')
        self.disconnect_from_xyz()
        time.sleep(2)
        self.connect_to_xyz()

    def set_coordinates(self):
        """ Set coordinates """
        self.act_var.set('Set coordinates')
        x = self.x
        y = self.y
        z = self.z
        # Make some checks before send to the robot
        if (self.xs_var.get().isnumeric()):
            x = float(self.xs_var.get())
        if (self.ys_var.get().isnumeric()):
            y = float(self.ys_var.get())
        if (self.zs_var.get().isnumeric()):
            z = float(self.zs_var.get())
        # X limits
        if (x < self.lower_limit):
            x = self.lower_limit
        if (x > self.x_upper_limit):
            x = self.x_upper_limit
        # Y limits
        if (y < self.lower_limit):
            y = self.lower_limit
        if (y > self.y_upper_limit):
            y = self.y_upper_limit
        # Z limits
        if (z < self.z_lower_limit):
            z = self.z_lower_limit
        if (z > self.z_upper_limit):
            z = self.z_upper_limit
        # Send commands
        if (self.connected):
            self.x_position.set_value(ua.Variant(x, ua.VariantType.Float))
            self.y_position.set_value(ua.Variant(y, ua.VariantType.Float))
            self.z_position.set_value(ua.Variant(z, ua.VariantType.Float))

    def start_pattern(self, pattern):
        """ Perform patterns """
        self.act_var.set('Perform pattern')
        if (self.connected):
            if (pattern == 0):
                # Go home
                self.x_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 10
                time.sleep(3)
                # Move 1
                self.x_position.set_value(
                    ua.Variant(500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 20
                time.sleep(3)
                # Move 2
                self.x_position.set_value(
                    ua.Variant(500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 30
                time.sleep(3)
                # Move 3
                self.x_position.set_value(
                    ua.Variant(1000.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 40
                time.sleep(3)
                # Move 4
                self.x_position.set_value(
                    ua.Variant(1000.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 50
                time.sleep(3)
                # Move 5
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 60
                time.sleep(3)
                # Move 6
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 70
                time.sleep(3)
                # Move 7
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 80
                time.sleep(3)
                # Go home
                self.x_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 100
                time.sleep(3)
                self.task_progress['value'] = 0
            elif (pattern == 1):
                # Go home
                self.x_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 20
                time.sleep(3)
                # Move 1
                self.x_position.set_value(
                    ua.Variant(1000.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1000.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 40
                time.sleep(3)
                # Move 2
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 60
                time.sleep(3)
                # Move 3
                self.x_position.set_value(
                    ua.Variant(1000.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1000.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 80
                time.sleep(3)
                # Go home
                self.x_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 100
                time.sleep(3)
                self.task_progress['value'] = 0
            elif (pattern == 2):
                # Move home
                self.x_position.set_value(
                    ua.Variant(10.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(10.0, ua.VariantType.Float))
                self.task_progress['value'] = 20
                time.sleep(5)
                # Move 1
                self.x_position.set_value(
                    ua.Variant(500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.task_progress['value'] = 40
                time.sleep(5)
                # Move 2
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.task_progress['value'] = 60
                time.sleep(5)
                # Move 3
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(500.0, ua.VariantType.Float))
                self.task_progress['value'] = 80
                time.sleep(5)
                # Move home
                self.x_position.set_value(
                    ua.Variant(10.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(10.0, ua.VariantType.Float))
                self.task_progress['value'] = 100
                time.sleep(2)
                self.task_progress['value'] = 0
            elif (pattern == 3):
                # Move home
                self.go_home()
                self.task_progress['value'] = 5
                time.sleep(3)
                # Increase velocity
                self.x_velocity.set_value(
                    ua.Variant(800.0, ua.VariantType.Float))
                self.y_velocity.set_value(
                    ua.Variant(800.0, ua.VariantType.Float))
                # Move 1
                self.x_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.task_progress['value'] = 10
                time.sleep(3)
                self.z_position.set_value(
                    ua.Variant(40.0, ua.VariantType.Float))
                self.task_progress['value'] = 15
                time.sleep(1)
                self.output_1.set_value(
                    ua.Variant(True, ua.VariantType.Boolean))
                time.sleep(1)
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                time.sleep(1)
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.task_progress['value'] = 20
                time.sleep(3)
                self.output_1.set_value(
                    ua.Variant(False, ua.VariantType.Boolean))
                self.task_progress['value'] = 25
                time.sleep(3)
                # Move 2
                self.x_position.set_value(
                    ua.Variant(340.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.task_progress['value'] = 30
                time.sleep(3)
                self.z_position.set_value(
                    ua.Variant(40.0, ua.VariantType.Float))
                self.task_progress['value'] = 35
                time.sleep(1)
                self.output_1.set_value(
                    ua.Variant(True, ua.VariantType.Boolean))
                self.task_progress['value'] = 40
                time.sleep(1)
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 45
                time.sleep(1)
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.task_progress['value'] = 50
                time.sleep(3)
                self.output_1.set_value(
                    ua.Variant(False, ua.VariantType.Boolean))
                self.task_progress['value'] = 55
                time.sleep(3)
                # Move 3
                self.x_position.set_value(
                    ua.Variant(650.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.task_progress['value'] = 60
                time.sleep(3)
                self.z_position.set_value(
                    ua.Variant(40.0, ua.VariantType.Float))
                self.task_progress['value'] = 65
                time.sleep(1)
                self.output_1.set_value(
                    ua.Variant(True, ua.VariantType.Boolean))
                self.task_progress['value'] = 70
                time.sleep(1)
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 75
                time.sleep(1)
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.task_progress['value'] = 80
                time.sleep(3)
                self.output_1.set_value(
                    ua.Variant(False, ua.VariantType.Boolean))
                self.task_progress['value'] = 85
                time.sleep(3)
                # Move home
                self.x_position.set_value(
                    ua.Variant(1005.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.task_progress['value'] = 90
                time.sleep(3)
                self.z_position.set_value(
                    ua.Variant(40.0, ua.VariantType.Float))
                self.task_progress['value'] = 95
                time.sleep(1)
                self.output_1.set_value(
                    ua.Variant(True, ua.VariantType.Boolean))
                time.sleep(1)
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                time.sleep(1)
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                time.sleep(3)
                self.output_1.set_value(
                    ua.Variant(False, ua.VariantType.Boolean))
                self.task_progress['value'] = 100
                time.sleep(3)
                # Move home
                self.go_home()
                self.task_progress['value'] = 0
                self.x_velocity.set_value(
                    ua.Variant(self.x_vel, ua.VariantType.Float))
                self.y_velocity.set_value(
                    ua.Variant(self.y_vel, ua.VariantType.Float))
                time.sleep(3)
            elif (pattern == 4):
                # Move home
                self.x_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 10
                time.sleep(2)
                # Increase velocity and acceleration
                self.x_vel = 1000
                self.y_vel = 1000
                self.z_vel = 1000
                self.x_acc = 1000
                self.y_acc = 1000
                self.z_acc = 1000
                self.x_velocity.set_value(
                    ua.Variant(self.x_vel, ua.VariantType.Float))
                self.y_velocity.set_value(
                    ua.Variant(self.y_vel, ua.VariantType.Float))
                self.z_velocity.set_value(
                    ua.Variant(self.z_vel, ua.VariantType.Float))
                self.x_acceleration.set_value(
                    ua.Variant(self.x_acc, ua.VariantType.Float))
                self.y_acceleration.set_value(
                    ua.Variant(self.y_acc, ua.VariantType.Float))
                self.z_acceleration.set_value(
                    ua.Variant(self.z_acc, ua.VariantType.Float))
                # Move 1
                self.x_position.set_value(
                    ua.Variant(625.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1705.0, ua.VariantType.Float))
                self.task_progress['value'] = 20
                time.sleep(2)
                self.z_position.set_value(
                    ua.Variant(136.0, ua.VariantType.Float))
                self.task_progress['value'] = 30
                time.sleep(1)
                self.output_1.set_value(
                    ua.Variant(True, ua.VariantType.Boolean))
                time.sleep(1)
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                time.sleep(1)
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1705.0, ua.VariantType.Float))
                self.task_progress['value'] = 40
                time.sleep(2)
                self.output_1.set_value(
                    ua.Variant(False, ua.VariantType.Boolean))
                self.task_progress['value'] = 50
                time.sleep(2)
                # Move 2
                self.x_position.set_value(
                    ua.Variant(925.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1705.0, ua.VariantType.Float))
                self.task_progress['value'] = 60
                time.sleep(2)
                self.z_position.set_value(
                    ua.Variant(154.0, ua.VariantType.Float))
                self.task_progress['value'] = 70
                time.sleep(1)
                self.output_1.set_value(
                    ua.Variant(True, ua.VariantType.Boolean))
                self.task_progress['value'] = 80
                time.sleep(1)
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 90
                time.sleep(1)
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1705.0, ua.VariantType.Float))
                self.task_progress['value'] = 95
                time.sleep(2)
                self.output_1.set_value(
                    ua.Variant(False, ua.VariantType.Boolean))
                self.task_progress['value'] = 100
                time.sleep(2)
                # Move home
                self.x_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 0
            elif (pattern == 5):
                # Move home
                self.x_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 10
                time.sleep(2)
                # Increase velocity and acceleration
                self.x_vel = 2000
                self.y_vel = 2000
                self.z_vel = 2000
                self.x_acc = 2000
                self.y_acc = 2000
                self.z_acc = 2000
                self.x_velocity.set_value(
                    ua.Variant(self.x_vel, ua.VariantType.Float))
                self.y_velocity.set_value(
                    ua.Variant(self.y_vel, ua.VariantType.Float))
                self.z_velocity.set_value(
                    ua.Variant(self.z_vel, ua.VariantType.Float))
                self.x_acceleration.set_value(
                    ua.Variant(self.x_acc, ua.VariantType.Float))
                self.y_acceleration.set_value(
                    ua.Variant(self.y_acc, ua.VariantType.Float))
                self.z_acceleration.set_value(
                    ua.Variant(self.z_acc, ua.VariantType.Float))
                # Move 1
                self.x_position.set_value(
                    ua.Variant(380.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1460.0, ua.VariantType.Float))
                self.task_progress['value'] = 20
                time.sleep(2)
                self.z_position.set_value(
                    ua.Variant(20.0, ua.VariantType.Float))
                self.task_progress['value'] = 30
                time.sleep(1)
                self.output_1.set_value(
                    ua.Variant(True, ua.VariantType.Boolean))
                time.sleep(1)
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                time.sleep(1)
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1705.0, ua.VariantType.Float))
                self.task_progress['value'] = 40
                time.sleep(2)
                self.output_1.set_value(
                    ua.Variant(False, ua.VariantType.Boolean))
                self.task_progress['value'] = 50
                time.sleep(2)
                # Move 2
                self.x_position.set_value(
                    ua.Variant(780.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1460.0, ua.VariantType.Float))
                self.task_progress['value'] = 60
                time.sleep(2)
                self.z_position.set_value(
                    ua.Variant(20.0, ua.VariantType.Float))
                self.task_progress['value'] = 70
                time.sleep(1)
                self.output_1.set_value(
                    ua.Variant(True, ua.VariantType.Boolean))
                self.task_progress['value'] = 80
                time.sleep(1)
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 90
                time.sleep(1)
                self.x_position.set_value(
                    ua.Variant(1500.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(1705.0, ua.VariantType.Float))
                self.task_progress['value'] = 95
                time.sleep(2)
                self.output_1.set_value(
                    ua.Variant(False, ua.VariantType.Boolean))
                self.task_progress['value'] = 100
                time.sleep(2)
                # Move home
                self.x_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.y_position.set_value(
                    ua.Variant(5.0, ua.VariantType.Float))
                self.z_position.set_value(
                    ua.Variant(400.0, ua.VariantType.Float))
                self.task_progress['value'] = 0

    def scan_area(self, s_type):
        """ Scan area at the center of the scanner. """
        if (s_type == 0):
            # Move home
            self.go_home()
            self.task_progress['value'] = 10
            time.sleep(3)
            # Move 1
            self.x_position.set_value(
                ua.Variant(600.0, ua.VariantType.Float))
            self.y_position.set_value(
                ua.Variant(5.0, ua.VariantType.Float))
            self.z_position.set_value(
                ua.Variant(20.0, ua.VariantType.Float))
            self.task_progress['value'] = 30
            time.sleep(20)
            # Move 2
            self.x_position.set_value(
                ua.Variant(600.0, ua.VariantType.Float))
            self.y_position.set_value(
                ua.Variant(1750.0, ua.VariantType.Float))
            self.z_position.set_value(
                ua.Variant(20.0, ua.VariantType.Float))
            self.task_progress['value'] = 60
            time.sleep(20)
            # Move home
            self.go_home()
            self.task_progress['value'] = 100
            time.sleep(3)
            self.task_progress['value'] = 0
        elif (s_type == 1):
            if (not self.is_moving_scanner):
                self.is_moving_scanner = True
                self.act_var.set('Hyperscpectral scanning started')
            else:
                self.is_moving_scanner = False
                try:
                    self.new_x = self.x_encoder.get_value()
                    self.new_y = self.y_encoder.get_value()
                    self.new_z = self.z_encoder.get_value()
                    self.move_x_counter = 1
                    self.move_y_counter = 1
                except:
                    pass
                self.act_var.set('Hyperscpectral scanning stopped')
        elif (s_type == 2):
            """ Add scanning path """
            self.act_var.set('Scanning initial position')
            if (self.connected):
                self.x_position.set_value(ua.Variant(
                    self.points[0][0], ua.VariantType.Float))
                self.y_position.set_value(ua.Variant(
                    self.points[0][1], ua.VariantType.Float))
                self.z_position.set_value(ua.Variant(
                    self.points[0][2], ua.VariantType.Float))
        elif (s_type == 3):
            """ Add scanning path """
            self.connect_robot()

    # Socket connection with hyperspectral
    def connect_robot(self):
        # Connect or disconnect from robot
        if (self.robot.get_status()):
            self.scan_4.config(text='Start Socket')
            self.robot.disconnect_robot()
            self.init_scanning = False
        else:
            self.scan_4.config(text='Stop Socket')
            self.robot.connect_robot()
        self.robot_sync = self.robot.get_status()
        self.trigger_robot()

    def trigger_robot(self):
        # Trigger robot
        robot_loop_thr = threading.Thread(target=self.get_robot_msgs)
        robot_loop_thr.daemon = True
        robot_loop_thr.start()

    def get_robot_msgs(self):
        while (self.robot_sync):
            rsp_msg = self.robot.receive_data()
            if ((rsp_msg[0] != None) and (rsp_msg[1] != None)):
                print(rsp_msg[0])
                if (rsp_msg[0] == 'start' and (not self.is_moving_scanner)):
                    self.scan_area(1)
                if (rsp_msg[0] == 'stop' and (self.is_moving_scanner)):
                    self.scan_area(1)
                    self.init_scanning = False

    def move_with_encoders(self, points, step):
        """ Perform movement by using the encoders. """
        try:
            if (math.isclose(float(self.x_encoder.get_value()), float(points[step][0]), abs_tol=0.009) and math.isclose(float(self.y_encoder.get_value()), float(points[step][1]), abs_tol=0.009) and math.isclose(float(self.z_encoder.get_value()), float(points[step][2]), abs_tol=0.009)):
                step = step + 1
            if (step >= len(points)):
                step = 0
            self.new_x = float(points[step][0])
            self.new_y = float(points[step][1])
            self.new_z = float(points[step][2])
            self.z_meter.amountusedvar.set(float(points[step][2]))
            self.move_x_counter = 1
            self.move_y_counter = 1
        except:
            pass
        return step

    def disconnect_from_xyz(self):
        """ Disconnect from robot """
        self.act_var.set('Disconnect')
        self.conns_var.set('Disconnecting from XYZ...')
        if ((self.client != None) and self.connected):
            self.connected = False
            time.sleep(2)
            try:
                self.client.disconnect()
            except:
                pass
            self.conns_var.set('Disconnected')

    def move_x(self, val):
        """ Get x axis value """
        if (self.mode == 1):
            self.act_var.set('Move X')
            self.x_scl_val.set('x: ' + str(math.floor(float(val))))
            # self.new_x = round(float(val), 2)
            self.new_x = float(val)
            self.move_x_counter = 1
        else:
            self.x_scl_val.set('x: ' + str(math.floor(float(val))))

    def move_y(self, val):
        """ Get y axis value """
        if (self.mode == 1):
            self.act_var.set('Move Y')
            self.y_scl_val.set('y: ' + str(math.floor(float(val))))
            # self.new_y = round(float(val), 2)
            self.new_y = float(val)
            self.move_y_counter = 1
        else:
            self.y_scl_val.set('y: ' + str(math.floor(float(val))))

    def trigger_v1(self):
        """ Trigger valve 1 """
        self.act_var.set('Valve 1')
        if (self.valves[0] == 0):
            self.valves[0] = 1
            self.v1_var.set('ON')
            if (self.connected):
                self.output_1.set_value(
                    ua.Variant(True, ua.VariantType.Boolean))
        else:
            self.valves[0] = 0
            self.v1_var.set('OFF')
            if (self.connected):
                self.output_1.set_value(ua.Variant(
                    False, ua.VariantType.Boolean))

    def trigger_v2(self):
        """ Trigger valve 2 """
        self.act_var.set('Valve 2')
        if (self.valves[1] == 0):
            self.valves[1] = 1
            self.v2_var.set('ON')
            if (self.connected):
                self.output_2.set_value(
                    ua.Variant(True, ua.VariantType.Boolean))
        else:
            self.valves[1] = 0
            self.v2_var.set('OFF')
            if (self.connected):
                self.output_2.set_value(ua.Variant(
                    False, ua.VariantType.Boolean))

    def change_mode(self):
        if (self.mode == 0):
            self.air_cb_m_var.set('Manual')
            self.mode = 1
        else:
            self.air_cb_m_var.set('Autonomous')
            self.mode = 0

    def go_home(self):
        """ Homing """
        self.act_var.set('Homing')
        if (self.connected):
            # Init vars
            self.move_x_counter = 1
            self.move_y_counter = 1
            self.new_x = 5
            self.new_y = 5
            self.new_z = 20
            self.x = 5
            self.y = 5
            self.z = 20
            self.x_var.set(str(self.x))
            self.y_var.set(str(self.y))
            self.z_var.set(str(self.z))
            self.x_scl_val.set('x: 5')
            self.x_scl['value'] = 5
            self.y_scl_val.set('y: 5')
            self.y_scl['value'] = 5
            self.z_meter.amountusedvar.set(self.z)
            # Move to home
            self.x_velocity.set_value(
                ua.Variant(self.x_vel, ua.VariantType.Float))
            self.y_velocity.set_value(
                ua.Variant(self.y_vel, ua.VariantType.Float))
            self.z_velocity.set_value(
                ua.Variant(self.z_vel, ua.VariantType.Float))
            self.x_position.set_value(ua.Variant(self.x, ua.VariantType.Float))
            self.y_position.set_value(ua.Variant(self.y, ua.VariantType.Float))
            self.z_position.set_value(ua.Variant(self.z, ua.VariantType.Float))

    def connect_to_xyz(self, home=False):
        """ Try to connect with the robot """
        self.act_var.set('Connect')
        self.conns_var.set('Connecting to XYZ...')
        while (self.connected == False):
            try:
                # Connect to the external client
                self.client = Client(self.IP)
                self.client.connect()
                # Wait for a while
                time.sleep(2)
                self.global_variables = self.client.get_objects_node().get_child([
                    '0:Server',
                    '4:CPX-E-CEC-C1',
                    '3:Resources',
                    '4:Application',
                    '3:GlobalVars',
                    '4:GVL'
                ])
                self.x_position = self.global_variables.get_child(
                    '4:TargetPosition'
                ).get_child('4:X')
                self.y_position = self.global_variables.get_child(
                    '4:TargetPosition'
                ).get_child('4:Y')
                self.z_position = self.global_variables.get_child(
                    '4:TargetPosition'
                ).get_child('4:Z')
                self.x_encoder = self.global_variables.get_child(
                    '4:ActualPosition'
                ).get_child('4:X')
                self.y_encoder = self.global_variables.get_child(
                    '4:ActualPosition'
                ).get_child('4:Y')
                self.z_encoder = self.global_variables.get_child(
                    '4:ActualPosition'
                ).get_child('4:Z')
                self.x_velocity = self.global_variables.get_child(
                    '4:DesiredVelocity'
                ).get_child('4:X')
                self.y_velocity = self.global_variables.get_child(
                    '4:DesiredVelocity'
                ).get_child('4:Y')
                self.z_velocity = self.global_variables.get_child(
                    '4:DesiredVelocity'
                ).get_child('4:Z')
                self.x_acceleration = self.global_variables.get_child(
                    '4:DesiredAcceleration'
                ).get_child('4:X')
                self.y_acceleration = self.global_variables.get_child(
                    '4:DesiredAcceleration'
                ).get_child('4:Y')
                self.z_acceleration = self.global_variables.get_child(
                    '4:DesiredAcceleration'
                ).get_child('4:X')
                self.soft_panic = self.global_variables.get_child(
                    '4:swPanicBtn')
                # Valves
                self.output_1 = self.global_variables.get_child('4:DO_0')
                self.output_2 = self.global_variables.get_child('4:DO_1')
                # Final configuration
                self.connected = True
                self.conns_var.set('Connected')
                # Set velocity and acceleration
                self.set_settings()
                if (home):
                    # Go home
                    self.go_home()
            except:
                self.connected = False
                self.conns_var.set(
                    'Something went wrong with the connection with XYZ'
                )
            # Wait for a while
            time.sleep(2)

    def set_settings(self):
        """ Modify velocity and acceleration and set init coordinates. """
        self.x = self.x_encoder.get_value()
        self.y = self.y_encoder.get_value()
        self.z = self.z_encoder.get_value()
        self.new_x = self.x_encoder.get_value()
        self.new_y = self.y_encoder.get_value()
        self.new_z = self.z_encoder.get_value()
        if ((self.x <= 5) and (self.y <= 5)):
            self.go_home()
        self.x_velocity.set_value(ua.Variant(self.x_vel, ua.VariantType.Float))
        self.y_velocity.set_value(ua.Variant(self.y_vel, ua.VariantType.Float))
        self.z_velocity.set_value(ua.Variant(self.z_vel, ua.VariantType.Float))
        self.x_acceleration.set_value(
            ua.Variant(self.x_acc, ua.VariantType.Float))
        self.y_acceleration.set_value(
            ua.Variant(self.y_acc, ua.VariantType.Float))
        self.z_acceleration.set_value(
            ua.Variant(self.z_acc, ua.VariantType.Float))
        # Inform UI
        self.xvel_var.set(self.x_velocity.get_value())
        self.yvel_var.set(self.y_velocity.get_value())
        self.zvel_var.set(self.z_velocity.get_value())
        self.xacc_var.set(self.x_acceleration.get_value())
        self.yacc_var.set(self.y_acceleration.get_value())
        self.zacc_var.set(self.z_acceleration.get_value())


def main():
    try:
        app = XYZApp()
        app.mainloop()
    except:
        print('Error')


if __name__ == '__main__':
    main()
