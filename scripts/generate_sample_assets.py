from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

BASE = Path(__file__).resolve().parents[1]
IMAGES = BASE / 'sample-data' / 'images'
MANUALS = BASE / 'sample-data' / 'manuals'
IMAGES.mkdir(parents=True, exist_ok=True)
MANUALS.mkdir(parents=True, exist_ok=True)


def make_alarm_image(path: Path, title: str, lines: list[str]):
    image = Image.new('RGB', (1200, 720), color=(17, 29, 51))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    draw.rectangle((40, 40, 1160, 680), outline=(99, 179, 255), width=4)
    draw.text((80, 90), title, fill=(233, 238, 247), font=font)
    y = 180
    for line in lines:
        draw.text((80, y), line, fill=(252, 165, 165) if 'ALM' in line or 'LOW' in line else (233, 238, 247), font=font)
        y += 80
    image.save(path)


def make_pdf(path: Path):
    c = canvas.Canvas(str(path), pagesize=letter)
    width, height = letter
    c.setFont('Helvetica-Bold', 16)
    c.drawString(54, height - 54, 'Conveyor and Alarm Response Quick Manual')
    c.setFont('Helvetica', 11)
    lines = [
        'Alarm ALM-14: Sensor B17 blocked. Stop the line and inspect the sensor lens before restart.',
        'If motor overload follows ALM-14, check for film wrapped around the drive roller.',
        'Reset sequence: guarded stop, clean sensor, clear film debris, jog mode, confirm current normal.',
        'For recurring alarms, re-center the film roll and verify nip roller tension is at the standard mark.',
        'Escalate to maintenance if the same alarm repeats after cleaning and alignment checks.',
    ]
    y = height - 96
    for line in lines:
        c.drawString(54, y, line)
        y -= 26
    c.showPage()
    c.setFont('Helvetica-Bold', 14)
    c.drawString(54, height - 54, 'Field checklist')
    c.setFont('Helvetica', 11)
    checklist = [
        '1. Lock out before clearing wrapped film by hand.',
        '2. Clean sensor B17 and confirm reflector is aligned.',
        '3. Jog the conveyor twice before full-speed restart.',
        '4. Record alarm code, time, and operator comments in the shift log.',
    ]
    y = height - 100
    for item in checklist:
        c.drawString(54, y, item)
        y -= 24
    c.save()


if __name__ == '__main__':
    make_alarm_image(IMAGES / 'pressure_panel_alarm.png', 'COMP-7 STATUS PANEL', ['LOW SUCTION PRESSURE', 'CHECK FILTER / LEAKS', 'DRAIN VALVE VERIFY CLOSED'])
    make_alarm_image(IMAGES / 'conveyor_sensor_alarm.png', 'PX-200 HMI', ['ALM-14 SENSOR B17 BLOCKED', 'RESET DISABLED', 'CLEAN LENS / ALIGN FILM'])
    make_pdf(MANUALS / 'conveyor_alarm_response.pdf')
    print('Generated sample images and PDF.')
