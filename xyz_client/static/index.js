var x_pos = document.getElementById('x_p');
var y_pos = document.getElementById('y_p');
var z_pos = document.getElementById('z_p');
var x_vel = document.getElementById('x_v');
var y_vel = document.getElementById('y_v');
var z_vel = document.getElementById('z_v');
var x_acc = document.getElementById('x_a');
var y_acc = document.getElementById('y_a');
var z_acc = document.getElementById('z_a');
var conn = document.getElementById('conn');
var act = document.getElementById('act');
var pro = document.getElementById('pro');

disconnect();

// Init 3D chart
d3.csv('/static/demo_init.csv').then((rows) => {
    function unpack(rows, key) {
        return rows.map(function (row) { return row[key]; });
    }

    var x = unpack(rows, 'x');
    var y = unpack(rows, 'y');
    var z = unpack(rows, 'z');
    const layout = {
        title: 'Global Font',
        font: {
            family: 'Courier New, monospace',
            color: '#FFFFFF'
        },
        height: 400,
        margin: {
            l: 0,
            r: 0,
            b: 0,
            t: 0,
            pad: 0,
        },
        paper_bgcolor: '#343a40',
        scene: {
            xaxis: {
                spikecolor: 'green',
                spikesides: true,
                showgrid: true,
                zeroline: false,
                showline: true,
                gridcolor: '#FFFFFF',
                zerolinecolor: '#FFFFFF',
                linecolor: '#FFFFFF'
            },
            yaxis: {
                spikecolor: 'green',
                spikesides: true,
                showgrid: true,
                zeroline: false,
                showline: true,
                gridcolor: '#FFFFFF',
                zerolinecolor: '#FFFFFF',
                linecolor: '#FFFFFF'
            },
            zaxis: {
                spikecolor: 'green',
                spikesides: true,
                showgrid: true,
                zeroline: false,
                showline: true,
                gridcolor: '#FFFFFF',
                zerolinecolor: '#FFFFFF',
                linecolor: '#FFFFFF'
            }
        }
    };
    const config = {
        displayModeBar: false
    };
    Plotly.newPlot('3d-chart', [{
        type: 'scatter3d',
        mode: 'lines',
        x: x,
        y: y,
        z: z,
        opacity: 1,
        line: {
            width: 5,
            color: 'red',
            reversescale: false
        },
    }], layout, config);
});

function updateChart(file) {
    d3.csv(file).then((rows) => {
        function unpack(rows, key) {
            return rows.map(function (row) { return row[key]; });
        }
        var x = unpack(rows, 'x');
        var y = unpack(rows, 'y');
        var z = unpack(rows, 'z');
        const layout = {
            title: 'Global Font',
            font: {
                family: 'Courier New, monospace',
                color: '#FFFFFF'
            },
            height: 400,
            margin: {
                l: 0,
                r: 0,
                b: 0,
                t: 0,
                pad: 0,
            },
            paper_bgcolor: '#343a40',
            scene: {
                xaxis: {
                    spikecolor: 'green',
                    spikesides: true,
                    showgrid: true,
                    zeroline: false,
                    showline: true,
                    gridcolor: '#FFFFFF',
                    zerolinecolor: '#FFFFFF',
                    linecolor: '#FFFFFF'
                },
                yaxis: {
                    spikecolor: 'green',
                    spikesides: true,
                    showgrid: true,
                    zeroline: false,
                    showline: true,
                    gridcolor: '#FFFFFF',
                    zerolinecolor: '#FFFFFF',
                    linecolor: '#FFFFFF'
                },
                zaxis: {
                    spikecolor: 'green',
                    spikesides: true,
                    showgrid: true,
                    zeroline: false,
                    showline: true,
                    gridcolor: '#FFFFFF',
                    zerolinecolor: '#FFFFFF',
                    linecolor: '#FFFFFF'
                }
            }
        };
        const config = {
            displayModeBar: false,
        };
        Plotly.newPlot('3d-chart', [{
            type: 'scatter3d',
            mode: 'lines',
            x: x,
            y: y,
            z: z,
            opacity: 1,
            line: {
                width: 5,
                color: 'red',
                reversescale: false
            },
        }], layout, config);
    });
}

// This method will add a new row
function addNewRow(record) {
    var table = document.getElementById('points-table');
    var rowCount = table.rows.length;
    var cellCount = table.rows[0].cells.length;
    console.log(rowCount)
    var row = table.insertRow(rowCount);
    for (var i = 0; i < cellCount; i++) {
        var cell = row.insertCell(i);
        cell.innerHTML = '<td>' + record[i] + '</td>';
    }
}
// Read file with points (.txt)
function readFilesTXT() {
    $.ajax({
        type: 'GET',
        url: '/read_points',
        success: (result) => {
            console.log(result)
            if (result != '') {
                for (var i = 0; i < result.length; i++) {
                    var record = result[i]
                    record = record.replace(/(\r\n|\n|\r)/gm, '');
                    row = record.split(',');
                    addNewRow(row);
                }
                act.innerHTML = 'Reading...'
            }
        }
    });
}
// This method will add a new row
function addNewRowCsv(record) {
    var table = document.getElementById('points-table');
    var rowCount = table.rows.length;
    var cellCount = table.rows[0].cells.length;
    var row = table.insertRow(rowCount);
    var array = Object.values(record)
    for (var i = 0; i < cellCount; i++) {
        var cell = row.insertCell(i);
        cell.innerHTML = '<td>' + array[i] + '</td>';
    }
}
// Read file with points (.csv)
function readFiles() {
    updateChart('/uploads/points.csv');
    $.ajax({
        type: 'GET',
        url: '/read_points_csv',
        contentType: 'application/json',
        dataType: 'json',
        success: (result) => {
            if (result != '') {
                clearPoints();
                for (var i = 0; i < result.length; i++) {
                    addNewRowCsv(result[i]);
                }
                act.innerHTML = 'Reading...'
            }
        }
    });
}
// Clear points
function clearPoints() {
    var table = document.getElementById('points-table-body');
    table.innerHTML = '<tr></tr>';

}
// Connect to the robot
function connect() {
    act.innerHTML = 'Connecting...'
    $.ajax({
        type: 'GET',
        url: '/connect',
        success: (result) => {
            if ((result != 'connection_failed') && (result != 'already_connected')) {
                console.log(result)
                conn.innerHTML = 'Connected';
                updateUi();
            } else if (result == 'connection_failed') {
                conn.innerHTML = 'Connection failed';
            } else if (result == 'already_connected') {
                conn.innerHTML = 'Already connected. Disconnect and reconnect.';
            }
            act.innerHTML = '...'
        }
    });
}
function sleep(milliseconds) {
    const date = Date.now();
    let currentDate = null;
    do {
        currentDate = Date.now();
    } while (currentDate - date < milliseconds);
}
// Disconnect from robot
function disconnect() {
    act.innerHTML = 'Disconnecting...';
    $.ajax({
        type: 'GET',
        url: '/disconnect',
        success: (result) => {
            console.log(result)
            conn.innerHTML = 'Disconnected';
            act.innerHTML = '...';
            sleep(2000);
            updateStatus = true;
            updateUi();
        }
    });
}
// Connect to the robot
function startProcess() {
    $.ajax({
        type: 'GET',
        url: '/start_pandas',
        success: (result) => {
            console.log(result)
        }
    });
}
// Stop process
function stopProcess() {
    $.ajax({
        type: 'GET',
        url: '/stop',
        success: (result) => {
            console.log(result)
        }
    });
}
// Download report
function downloadReport() {
    $.ajax({
        type: 'GET',
        url: '/download_report',
        success: (result) => {
            if (result != 'no_file') {
                const blob = new Blob([result], { type: 'text/csv' });
                const url = window.URL.createObjectURL(blob)
                const a = document.createElement('a')
                a.setAttribute('href', url)
                a.setAttribute('download', 'results.csv');
                a.click()
            }
            else {
                console.log('No file');
            }
        }
    });
}
// Go home
function homing() {
    act.innerHTML = 'Homing...';
    $.ajax({
        type: 'GET',
        url: '/homing',
        success: (result) => {
            if (result == 'homing') {
                act.innerHTML = 'homing...';
            } else {
                act.innerHTML = 'Homing failed';
            }
        }
    });
}
// Update UI every one second
var updateStatus = false
updateInterval = null
function updateUi() {
    if (updateStatus == false) {
        updateStatus = true
        updateInterval = setInterval(() => {
            $.ajax({
                type: 'GET',
                url: '/update_ui',
                contentType: 'application/json',
                dataType: 'json',
                success: (result) => {
                    // Update values on dashboard
                    if (Object.keys(result).length > 0) {
                        x_pos.innerHTML = result.v3;
                        y_pos.innerHTML = result.v4;
                        z_pos.innerHTML = result.v5;
                        x_vel.innerHTML = result.v6;
                        y_vel.innerHTML = result.v7;
                        z_vel.innerHTML = result.v8;
                        x_acc.innerHTML = result.v9;
                        y_acc.innerHTML = result.v10;
                        z_acc.innerHTML = result.v11;
                    } else {
                        x_pos.innerHTML = '...';
                        y_pos.innerHTML = '...';
                        z_pos.innerHTML = '...';
                        x_vel.innerHTML = '...';
                        y_vel.innerHTML = '...';
                        z_vel.innerHTML = '...';
                        x_acc.innerHTML = '...';
                        y_acc.innerHTML = '...';
                        z_acc.innerHTML = '...';
                    }
                }
            });
        }, 500);
    } else {
        // Stop refreshing
        clearInterval(updateInterval);
        // Clear dashboard
        updateStatus = false
        x_pos.innerHTML = '...';
        y_pos.innerHTML = '...';
        z_pos.innerHTML = '...';
        x_vel.innerHTML = '...';
        y_vel.innerHTML = '...';
        z_vel.innerHTML = '...';
        x_acc.innerHTML = '...';
        y_acc.innerHTML = '...';
        z_acc.innerHTML = '...';
    }
}