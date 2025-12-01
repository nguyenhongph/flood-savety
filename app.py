from flask import Flask, render_template, request, redirect, url_for, session
import folium
from folium.plugins import HeatMap, LocateControl
from flask_sqlalchemy import SQLAlchemy
import os

app = Flask(__name__)
app.secret_key = 'khoa_bi_mat_khong_duoc_tiet_lo'

# --- CẤU HÌNH DATABASE (SQLITE) ---
# Dữ liệu sẽ được lưu vào file 'data.db' cùng thư mục
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'data.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# --- ĐỊNH NGHĨA BẢNG DỮ LIỆU (MODEL) ---
# Tạo bảng tên là "report" với các cột: id, tên, tọa độ, mức độ
class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))  # Lưu họ tên/SĐT
    lat = db.Column(db.Float, nullable=False)
    lon = db.Column(db.Float, nullable=False)
    level = db.Column(db.Float, nullable=False)


# Lệnh này sẽ tự động tạo file data.db nếu chưa có
with app.app_context():
    db.create_all()


@app.route('/', methods=['GET', 'POST'])
def index():
    # --- XỬ LÝ LƯU VÀO DATABASE ---
    if request.method == 'POST':
        try:
            # Lấy dữ liệu từ Web
            req_name = request.form.get('fullname', 'Ẩn danh')  # Lấy tên (nếu có)
            req_lat = float(request.form['lat'])
            req_lon = float(request.form['lon'])
            req_level = float(request.form['level'])

            # Tạo một dòng dữ liệu mới
            new_report = Report(name=req_name, lat=req_lat, lon=req_lon, level=req_level)

            # Lưu vào Database
            db.session.add(new_report)
            db.session.commit()
            print("Đã lưu thành công vào SQL!")
        except Exception as e:
            print("Lỗi:", e)

        return redirect(url_for('index'))

    # --- ĐỌC DATABASE ĐỂ VẼ BẢN ĐỒ ---
    # Lấy toàn bộ dữ liệu từ bảng Report ra
    all_reports = Report.query.all()

    # Chuyển đổi dữ liệu SQL sang dạng List để vẽ Heatmap
    # Dạng: [[lat, lon, level], [lat, lon, level], ...]
    flood_data = []
    for r in all_reports:
        flood_data.append([r.lat, r.lon, r.level])

    # Vẽ bản đồ (Giữ nguyên logic cũ)
    center_lat, center_lon = 19.807, 105.776
    if len(flood_data) > 0:
        # Nếu có dữ liệu thì tâm bản đồ là điểm mới nhất
        center_lat, center_lon = flood_data[-1][0], flood_data[-1][1]

    m = folium.Map(location=[center_lat, center_lon], zoom_start=12, tiles='OpenStreetMap', zoom_control=False)
    LocateControl(auto_start=False).add_to(m)
    m.add_child(folium.LatLngPopup())

    HeatMap(flood_data, radius=15, blur=10, max_zoom=1,
            gradient={0.4: 'blue', 0.65: 'lime', 1: 'red'}).add_to(m)

    map_html = m._repr_html_()
    current_user = session.get('user_name', None)

    return render_template('index.html', map_view=map_html, count=len(flood_data), user=current_user)


# --- LOGIN / LOGOUT (Giữ nguyên) ---
@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    if username == 'admin' and password == '123':
        session['user_name'] = username
    return redirect(url_for('index'))


@app.route('/logout')
def logout():
    session.pop('user_name', None)
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True)