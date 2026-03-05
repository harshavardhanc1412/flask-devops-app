from flask import Flask,render_template,request,redirect,send_file,flash
import pandas as pd
import os
import io

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.secret_key = "filtered_csv_data"

req_cols = ["CO_NO","PARCEL_ID","DOR_UC","PA_UC","LND_SQFOOT","IMP_QUAL","CONST_CLASS","EFF_YR_BLT","ACT_YR_BLT","TOT_LVG_AREA","NO_BULDNG","NO_RES_UNTS","MULTI_PAR_SAL1","QUAL_CD1","VI_CD1","SALE_PRC1","SALE_YR1","SALE_MO1","OR_BOOK1","OR_PAGE1","CLERK_NO1","CENSUS_BK","PHY_ADDR1","PHY_ADDR2","PHY_CITY","PHY_ZIPCD","ALT_KEY"]


def bkpginstrument_logic(row):
    if row["MULTI_PAR_SAL1"] == "D":
        return str(row["OR_BOOK1"]) + str(row["OR_PAGE1"])
    elif row["MULTI_PAR_SAL1"] == "C":
        return row["CLERK_NO1"]
    else:
        return None
    
def uid_logic(row):
    if pd.notnull(row["ALT_KEY"]):
        return row["ALT_KEY"]
    elif pd.isnull(row["ALT_KEY"]):
        return row["PARCEL_ID"]
    else:
        return None
    
@app.route('/')
def home_page():
    return render_template("import_file.html")

@app.route('/populate', methods=['POST'])
def import_logic():
    if request.method == "POST":
        file = request.files['fileUpload']

        if file.filename.endswith('.csv'):
            filepath = os.path.join(app.config['UPLOAD_FOLDER'],file.filename)
            file.save(filepath)

            df = pd.read_csv(filepath, usecols=lambda c: c in req_cols, low_memory=False)

            df_filtered = df[((df["DOR_UC"] == 3) & (df["SALE_PRC1"] >= 250000)) | ((df["DOR_UC"] >= 10) & (df["DOR_UC"] <=49)  & (df["SALE_PRC1"] >= 100000))].copy()
 
            df_filtered["TOT_LND_ACRES"] = df_filtered["LND_SQFOOT"] / 43560

            df_filtered["TOT_LND_ACRES"] = df_filtered["TOT_LND_ACRES"].round(2)

            df_filtered["BKPGINSTRUMENT"] = df_filtered.apply(bkpginstrument_logic, axis=1)

            df_filtered["UID"] = df_filtered.apply(uid_logic, axis=1)

            df_county = pd.read_csv("./samples_data/county_data.csv")

            county_map = dict(zip(df_county["County Number"], df_county["County Name"]))

            df_filtered["COUNTYNAME"] = df_filtered["CO_NO"].map(county_map)

            df_proptype = pd.read_csv("C:/Users/Harsha/Downloads/Proptype_lookup (1).csv")

            proptype_map  = {
                (row["CO_NO"], row["DOR_UC"], row["PA_UC"]): row["PROPTYPE"]
                for _, row in df_proptype.iterrows()
            }

            df_filtered["PROPTYPE"] = df_filtered.apply(lambda row: proptype_map.get((row["CO_NO"], row["DOR_UC"], row["PA_UC"])),axis=1)


            df_links = pd.read_csv("./samples_data/Parcel and BkpgInstrument Links.csv")

            links_map_uid = dict(zip(df_links["county_name"],df_links["PID_Link"]))

            df_filtered["UIDLINK"] = df_filtered.apply(lambda row: links_map_uid.get(row['COUNTYNAME'], '').replace('{PARCEL_ID}', str(row['PARCEL_ID'])), axis=1)

            links_map_bkpginstrid = dict(zip(df_links["county_name"],df_links["BKPGINSTR_Link"]))

            df_filtered["BKPGINSTRUMENTLINK"] = df_filtered.apply(lambda row: links_map_bkpginstrid.get(row['COUNTYNAME'], '').replace('{bkpginstrument}', str(int(float(row['BKPGINSTRUMENT']))) if pd.notnull(row['BKPGINSTRUMENT']) else ''), axis=1)

            output = io.StringIO()
            df_filtered.to_csv(output, index=False)
            output.seek(0)


            # Send CSV to browser to download
            return send_file(
                io.BytesIO(output.getvalue().encode('utf-8')),
                mimetype='text/csv',
                as_attachment=True,
                download_name='filtered_data.csv'
            )

    else:
        return "Please Upload a CSV File"



if __name__ == '__main__':
    app.run(debug=True)