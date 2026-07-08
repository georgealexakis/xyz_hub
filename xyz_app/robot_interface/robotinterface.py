import socket


class RobotInterface():
    UDP_IP_T = ''
    UDP_PORT_T = 0
    UDP_IP_R = ''
    UDP_PORT_R = 0
    sock_t = None
    sock_r = None
    is_connected = False
    BUFFER_SIZE = 1024

    def __init__(self, t_ip='127.0.0.1', t_port=5005, r_ip='127.0.0.1', r_port=5006):
        """ Init socket connection for the robot interfacing. """
        self.UDP_IP_T = t_ip
        self.UDP_PORT_T = t_port
        self.UDP_IP_R = r_ip
        self.UDP_PORT_R = r_port

    def connect_robot(self):
        """ Connect with the robot. """
        if (self.is_connected == False):
            # Start connection
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.bind((self.UDP_IP_R, self.UDP_PORT_R))
            self.is_connected = True
        return self.is_connected

    def disconnect_robot(self):
        """ Disconnect from the robot. """
        if (self.is_connected == True):
            # Close connection
            self.sock.close()
            self.is_connected = False
        return self.is_connected

    def get_status(self):
        """ Get robot status connection. """
        return self.is_connected

    def send_data(self, msg):
        """ Send data to the robot. """
        msg_bytes = msg.encode('utf-8')
        self.sock_t = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock_t.sendto(msg_bytes, (self.UDP_IP_T, self.UDP_PORT_T))

    def receive_data(self):
        """ Receive data from the robot. """
        if (self.is_connected == True):
            try:
                data, addr = self.sock.recvfrom(self.BUFFER_SIZE)
                return data.decode('utf-8'), addr
            except:
                return None, None
        else:
            return None, None
