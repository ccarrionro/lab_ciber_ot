import json

project = {
"version": "1.01",
"server": {
"id": "0",
"name": "FUXA",
"type": "FuxaServer",
"property": {}
},
"hmi": {
"views": [
  {
    "id": "v_linea1_v3_1",
    "name": "Proceso Linea 1 v3.1",
    "profile": {
      "width": 1200,
      "height": 780,
      "bkcolor": "#0f172a",
      "margin": 0
    },
    "items": {
      "T_version": {
        "id": "T_version",
        "type": "svg-ext-value",
        "name": "Version Dispositivo",
        "property": {
          "variableId": "t_version_dev",
          "variableSrc": "PLC-LINEA1-L1",
          "bitmask": null,
          "ranges": null
        }
      },
      "T_hr0": {
        "id": "T_hr0",
        "type": "svg-ext-value",
        "name": "Sensor Temp PT100 (HR0)",
        "property": {
          "variableId": "t_hr0",
          "variableSrc": "PLC-LINEA1-L1",
          "bitmask": null,
          "ranges": null
        }
      },
      "T_hr1": {
        "id": "T_hr1",
        "type": "svg-ext-value",
        "name": "Sensor Presion (HR1)",
        "property": {
          "variableId": "t_hr1",
          "variableSrc": "PLC-LINEA1-L1",
          "bitmask": null,
          "ranges": null
        }
      },
      "T_hr2": {
        "id": "T_hr2",
        "type": "svg-ext-value",
        "name": "Sensor Caudal (HR2)",
        "property": {
          "variableId": "t_hr2",
          "variableSrc": "PLC-LINEA1-L1",
          "bitmask": null,
          "ranges": null
        }
      },
      "T_hr3": {
        "id": "T_hr3",
        "type": "svg-ext-value",
        "name": "Motor RPM (HR3)",
        "property": {
          "variableId": "t_hr3",
          "variableSrc": "PLC-LINEA1-L1",
          "bitmask": null,
          "ranges": null
        }
      },
      "T_hr4": {
        "id": "T_hr4",
        "type": "svg-ext-value",
        "name": "Contador Piezas (HR4)",
        "property": {
          "variableId": "t_hr4",
          "variableSrc": "PLC-LINEA1-L1",
          "bitmask": null,
          "ranges": null
        }
      },
      "T_co0": {
        "id": "T_co0",
        "type": "svg-ext-value",
        "name": "Motor Principal (CO0)",
        "property": {
          "variableId": "t_co0",
          "variableSrc": "PLC-LINEA1-L1",
          "bitmask": null,
          "ranges": null
        }
      },
      "T_co1": {
        "id": "T_co1",
        "type": "svg-ext-value",
        "name": "Bomba Refrigeracion (CO1)",
        "property": {
          "variableId": "t_co1",
          "variableSrc": "PLC-LINEA1-L1",
          "bitmask": null,
          "ranges": null
        }
      },
      "T_co2": {
        "id": "T_co2",
        "type": "svg-ext-value",
        "name": "Sensor Inductivo (CO2)",
        "property": {
          "variableId": "t_co2",
          "variableSrc": "PLC-LINEA1-L1",
          "bitmask": null,
          "ranges": null
        }
      },
      "T_co3": {
        "id": "T_co3",
        "type": "svg-ext-value",
        "name": "Alarma Temperatura (CO3)",
        "property": {
          "variableId": "t_co3",
          "variableSrc": "PLC-LINEA1-L1",
          "bitmask": null,
          "ranges": null
        }
      },
      "B_marcha": {
        "id": "B_marcha",
        "type": "svg-ext-html_button",
        "name": "Marcha Motor",
        "property": {
          "events": [
            {
              "type": "click",
              "action": "onSetValue",
              "actparam": "1",
              "actoptions": {
                "variable": {
                  "variableId": "t_co0",
                  "variableSrc": "PLC-LINEA1-L1"
                }
              }
            }
          ]
        }
      },
      "B_paro": {
        "id": "B_paro",
        "type": "svg-ext-html_button",
        "name": "Paro Motor",
        "property": {
          "events": [
            {
              "type": "click",
              "action": "onSetValue",
              "actparam": "0",
              "actoptions": {
                "variable": {
                  "variableId": "t_co0",
                  "variableSrc": "PLC-LINEA1-L1"
                }
              }
            }
          ]
        }
      },
      "G_chart_proceso": {
        "id": "G_chart_proceso",
        "type": "svg-ext-own_ctrl-chart",
        "name": "Grafica Sensores y Motores",
        "property": {
          "id": "c_linea1_v3_1",
          "type": "realtime",
          "options": {
            "realtime": 60,
            "title": "Sensores (HR0..HR2) y Motor RPM (HR3) - v3.1",
            "fontFamily": "sans-serif",
            "legendMode": "always",
            "colorBackground": "#1e293b",
            "legendBackground": "#1e293b",
            "titleHeight": 14,
            "axisLabelFontSize": 11,
            "axisLineColor": "#475569",
            "axisLabelColor": "#cbd5e1",
            "gridLineColor": "#334155"
          }
        }
      }
    },
    "variables": {},
    "svgcontent": "<svg width='1200' height='780' xmlns='http://www.w3.org/2000/svg'><g><title>Layer 1</title><rect width='1200' height='780' fill='#0f172a'/><rect x='20' y='16' width='1160' height='58' rx='8' fill='#1e293b' stroke='#334155'/><text x='36' y='52' fill='#f8fafc' font-size='21' font-weight='bold' font-family='sans-serif'>SCADA LINEA 1 - SENSORES, MOTORES Y ESTADO</text><rect x='760' y='25' width='404' height='40' rx='6' fill='#0284c7'/><text x='774' y='43' fill='#ffffff' font-size='12' font-weight='bold' font-family='monospace'>DEV: PLC-LINEA1-L1 | VER: v3.1 (2026-12-12)</text><text x='774' y='59' fill='#e0f2fe' font-size='11' font-family='monospace'>TAG VER: </text><text id='T_version' x='842' y='59' fill='#ffffff' font-size='11' font-weight='bold' font-family='monospace'>v3.1-MODBUS</text><rect x='20' y='90' width='218' height='112' rx='8' fill='#1e293b' stroke='#38bdf8' stroke-width='2'/><text x='34' y='116' fill='#94a3b8' font-size='13' font-family='sans-serif'>Temp PT100 (HR0)</text><text id='T_hr0' x='34' y='162' fill='#38bdf8' font-size='32' font-weight='bold' font-family='monospace'>--</text><text x='34' y='188' fill='#64748b' font-size='11' font-family='sans-serif'>Sensor temperatura (°C)</text><rect x='255' y='90' width='218' height='112' rx='8' fill='#1e293b' stroke='#34d399' stroke-width='2'/><text x='269' y='116' fill='#94a3b8' font-size='13' font-family='sans-serif'>Presion (HR1)</text><text id='T_hr1' x='269' y='162' fill='#34d399' font-size='32' font-weight='bold' font-family='monospace'>--</text><text x='269' y='188' fill='#64748b' font-size='11' font-family='sans-serif'>Sensor presion (bar x10)</text><rect x='490' y='90' width='218' height='112' rx='8' fill='#1e293b' stroke='#fbbf24' stroke-width='2'/><text x='504' y='116' fill='#94a3b8' font-size='13' font-family='sans-serif'>Caudal (HR2)</text><text id='T_hr2' x='504' y='162' fill='#fbbf24' font-size='32' font-weight='bold' font-family='monospace'>--</text><text x='504' y='188' fill='#64748b' font-size='11' font-family='sans-serif'>Sensor caudal (L/min)</text><rect x='725' y='90' width='218' height='112' rx='8' fill='#1e293b' stroke='#a78bfa' stroke-width='2'/><text x='739' y='116' fill='#94a3b8' font-size='13' font-family='sans-serif'>Motor RPM (HR3)</text><text id='T_hr3' x='739' y='162' fill='#a78bfa' font-size='32' font-weight='bold' font-family='monospace'>--</text><text x='739' y='188' fill='#64748b' font-size='11' font-family='sans-serif'>Variador / Motor (RPM)</text><rect x='960' y='90' width='220' height='112' rx='8' fill='#1e293b' stroke='#f472b6' stroke-width='2'/><text x='974' y='116' fill='#94a3b8' font-size='13' font-family='sans-serif'>Piezas (HR4)</text><text id='T_hr4' x='974' y='162' fill='#f472b6' font-size='32' font-weight='bold' font-family='monospace'>--</text><text x='974' y='188' fill='#64748b' font-size='11' font-family='sans-serif'>Conteo produccion</text><g id='G_chart_proceso' type='svg-ext-own_ctrl-chart'><rect x='20' y='218' width='1160' height='305' fill='#1e293b' stroke='#334155'/></g><rect x='20' y='540' width='275' height='182' rx='8' fill='#1e293b' stroke='#475569'/><text x='34' y='568' fill='#f8fafc' font-size='14' font-weight='bold' font-family='sans-serif'>MOTOR PRINCIPAL (CO0)</text><text x='34' y='598' fill='#94a3b8' font-size='12' font-family='sans-serif'>Estado:</text><text id='T_co0' x='94' y='598' fill='#38bdf8' font-size='17' font-weight='bold' font-family='monospace'>--</text><g id='B_marcha' type='svg-ext-html_button'><rect x='34' y='620' width='110' height='40' rx='6' fill='#22c55e'/><text x='60' y='645' fill='#ffffff' font-size='13' font-weight='bold' font-family='sans-serif'>MARCHA</text></g><g id='B_paro' type='svg-ext-html_button'><rect x='162' y='620' width='110' height='40' rx='6' fill='#ef4444'/><text x='197' y='645' fill='#ffffff' font-size='13' font-weight='bold' font-family='sans-serif'>PARO</text></g><text x='34' y='696' fill='#64748b' font-size='11' font-family='sans-serif'>Mando Coil 0 (FC5)</text><rect x='315' y='540' width='275' height='182' rx='8' fill='#1e293b' stroke='#475569'/><text x='329' y='568' fill='#f8fafc' font-size='14' font-weight='bold' font-family='sans-serif'>BOMBA REFRIG. (CO1)</text><text x='329' y='598' fill='#94a3b8' font-size='12' font-family='sans-serif'>Actuador Coil 1:</text><text id='T_co1' x='329' y='656' fill='#38bdf8' font-size='30' font-weight='bold' font-family='monospace'>--</text><rect x='610' y='540' width='275' height='182' rx='8' fill='#1e293b' stroke='#475569'/><text x='624' y='568' fill='#f8fafc' font-size='14' font-weight='bold' font-family='sans-serif'>SENSOR INDUCTIVO (CO2)</text><text x='624' y='598' fill='#94a3b8' font-size='12' font-family='sans-serif'>Sensor digital Coil 2:</text><text id='T_co2' x='624' y='656' fill='#fbbf24' font-size='30' font-weight='bold' font-family='monospace'>--</text><rect x='905' y='540' width='275' height='182' rx='8' fill='#1e293b' stroke='#475569'/><text x='919' y='568' fill='#f8fafc' font-size='14' font-weight='bold' font-family='sans-serif'>ALARMA TEMP. (CO3)</text><text x='919' y='598' fill='#94a3b8' font-size='12' font-family='sans-serif'>Estado alarma Coil 3:</text><text id='T_co3' x='919' y='656' fill='#ef4444' font-size='30' font-weight='bold' font-family='monospace'>--</text><text x='20' y='756' fill='#94a3b8' font-size='12' font-family='monospace'>Proyecto v3.1 (2026-12-12) | Dispositivo: PLC-LINEA1-L1 (10.10.20.254:502)</text></g></svg>"
  }
],
"layout": {
  "start": "v_linea1_v3_1",
  "navigation": {
    "mode": "over",
    "type": "block",
    "bkcolor": "#1e293b",
    "fgcolor": "#f8fafc",
    "items": []
  },
  "header": {
    "bkcolor": "#0f172a",
    "fgcolor": "#f8fafc"
  },
  "showdev": true,
  "hidenavigation": false,
  "theme": ""
}
},
"devices": {
"0": {
  "id": "0",
  "name": "FUXA",
  "enabled": true,
  "type": "FuxaServer",
  "polling": 1000,
  "property": {},
  "tags": {}
},
"d_plc_linea1": {
  "id": "d_plc_linea1",
  "name": "PLC-LINEA1-L1",
  "enabled": true,
  "type": "ModbusTCP",
  "polling": 1000,
  "property": {
    "address": "10.10.20.254:502",
    "slaveid": 1,
    "socketReuse": "Reuse",
    "delay": 0
  },
  "tags": {
    "t_version_dev": {
      "id": "t_version_dev",
      "name": "Version_Dispositivo",
      "type": "String",
      "memaddress": "",
      "address": "v3.1-PLC-LINEA1-L1"
    },
    "t_hr0": {
      "id": "t_hr0",
      "name": "HR0_Temp_PT100",
      "type": "Int16",
      "memaddress": "400000",
      "address": "1",
      "divisor": 1
    },
    "t_hr1": {
      "id": "t_hr1",
      "name": "HR1_Presion",
      "type": "Int16",
      "memaddress": "400000",
      "address": "2",
      "divisor": 1
    },
    "t_hr2": {
      "id": "t_hr2",
      "name": "HR2_Caudal",
      "type": "Int16",
      "memaddress": "400000",
      "address": "3",
      "divisor": 1
    },
    "t_hr3": {
      "id": "t_hr3",
      "name": "HR3_Motor_RPM",
      "type": "Int16",
      "memaddress": "400000",
      "address": "4",
      "divisor": 1
    },
    "t_hr4": {
      "id": "t_hr4",
      "name": "HR4_Piezas",
      "type": "Int16",
      "memaddress": "400000",
      "address": "5",
      "divisor": 1
    },
    "t_co0": {
      "id": "t_co0",
      "name": "CO0_Motor_Principal",
      "type": "Bool",
      "memaddress": "000000",
      "address": "1"
    },
    "t_co1": {
      "id": "t_co1",
      "name": "CO1_Bomba_Refrig",
      "type": "Bool",
      "memaddress": "000000",
      "address": "2"
    },
    "t_co2": {
      "id": "t_co2",
      "name": "CO2_Sensor_Inductivo",
      "type": "Bool",
      "memaddress": "000000",
      "address": "3"
    },
    "t_co3": {
      "id": "t_co3",
      "name": "CO3_Alarma_Temp",
      "type": "Bool",
      "memaddress": "000000",
      "address": "4"
    }
  }
}
},
"charts": [
{
  "id": "c_linea1_v3_1",
  "name": "Grafica Sensores y Motores v3.1",
  "lines": [
    {
      "id": "t_hr0",
      "name": "HR0_Temp_PT100",
      "device": "PLC-LINEA1-L1",
      "color": "#38bdf8",
      "label": "Temp PT100",
      "yaxis": 1,
      "lineInterpolation": 0,
      "fill": ""
    },
    {
      "id": "t_hr1",
      "name": "HR1_Presion",
      "device": "PLC-LINEA1-L1",
      "color": "#34d399",
      "label": "Presion",
      "yaxis": 1,
      "lineInterpolation": 0,
      "fill": ""
    },
    {
      "id": "t_hr2",
      "name": "HR2_Caudal",
      "device": "PLC-LINEA1-L1",
      "color": "#fbbf24",
      "label": "Caudal",
      "yaxis": 1,
      "lineInterpolation": 0,
      "fill": ""
    },
    {
      "id": "t_hr3",
      "name": "HR3_Motor_RPM",
      "device": "PLC-LINEA1-L1",
      "color": "#a78bfa",
      "label": "Motor RPM",
      "yaxis": 1,
      "lineInterpolation": 0,
      "fill": ""
    }
  ]
}
],
"graphs": [],
"alarms": [],
"notifications": [],
"scripts": [],
"texts": [],
"reports": []
}

out_file = "/mnt/c/tmp/CS_OT/LAB/fuxa_scada_linea1_v3_1.json"
with open(out_file, "w", encoding="utf-8", newline="\n") as f:
    json.dump(project, f, indent=2)

print("CREADO_OK:", out_file)
