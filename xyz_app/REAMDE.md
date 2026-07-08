# XYZ Robot

This is a main app that controls XYZ robot with the ui. It can control:

* X axis
* Y axis
* Z axis
* Move robot with specific patters
* Go home
* Robot monitoring

## Getting Started
 
* Plug the robot to the specific ethernet port
* Use a static IP to the computer
* Run the app
* Press connect to connect with the robot and use it

## Versions

Ther are 2 versions of the same implementation just for testing. The best will finally be chosen:

* Simple: this is a simple class with multiple threads that run everything.
* Advanced: this is a tk.Window child class that runs the app.

## Global XYZ robot limits:

* lower_limit = 5
* x_upper_limit = 1900
* y_upper_limit = 1750
* z_lower_limit = 20
* z_upper_limit = 400

# Robot limits for hyperspectral

* lower_limit = 5
* x_upper_limit = 1700
* y_upper_limit = 1750
* z_lower_limit = 20
* z_upper_limit = 200

* x_vel = 100
* y_vel = 100
* z_vel = 100
* x_acc = 300
* y_acc = 300
* z_acc = 300
       
## Metrics

All metrics in the app is in millimeters
