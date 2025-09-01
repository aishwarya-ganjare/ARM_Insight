from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.template import RequestContext
from django.contrib import messages
from django.http import HttpResponse
from datetime import datetime
import pymysql
from datetime import date
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.conf import settings
import random
import pandas as pd
import os 
import matplotlib.pyplot as plt
from django.core.files.storage import FileSystemStorage
import seaborn as sns
import uuid
import time
from mlxtend.preprocessing import TransactionEncoder
from mlxtend.frequent_patterns import apriori, fpgrowth, association_rules

import os, uuid, time
import pandas as pd
from django.conf import settings
from django.shortcuts import render
from mlxtend.preprocessing import TransactionEncoder
from mlxtend.frequent_patterns import apriori, fpgrowth, association_rules
import matplotlib.pyplot as plt
import seaborn as sns

arm_insight_db=pymysql.connect(host="localhost",user="root",password="root",database="arm_insight_database")
cursor=arm_insight_db.cursor()

def preprocess(request):
    context = {}

    if request.method == 'POST':
        dataset = request.FILES.get('dataset')
        if not dataset:
            context['msg'] = "Please upload a CSV file."
            return render(request, 'preprocess', context)

        fs = FileSystemStorage()
        filename = fs.save(dataset.name, dataset)
        file_path = fs.path(filename)

        try:
            df = pd.read_csv(file_path)
        except Exception as e:
            context['msg'] = f"Error reading CSV: {e}"
            return render(request, 'preprocess', context)

        # Extract dataset details
        context['dataset_name'] = dataset.name  # Show uploaded file name
        context['num_rows'] = df.shape[0]  # Number of rows
        context['columns'] = df.columns.tolist()  # Column names

        fs.delete(filename)  # Delete file after processing

    return render(request, 'preprocess.html', context)

def comparison_analysis(request):
    context = {}

    if request.method == 'POST':
        dataset = request.FILES.get('dataset')
        if not dataset:
            context['msg'] = "Please upload a CSV file to compare algorithms."
            return render(request, 'comparison_analysis.html', context)

        fs = FileSystemStorage()
        filename = fs.save(dataset.name, dataset)
        file_path = fs.path(filename)

        try:
            df = pd.read_csv(file_path)
        except Exception as e:
            context['msg'] = f"Error reading CSV: {e}"
            return render(request, 'comparison_analysis.html', context)

        df.fillna(0, inplace=True)
        df = df.applymap(str)

        transactions = []
        for _, row in df.iterrows():
            transaction = [str(item) for item in row if item not in ['0', 'nan', '']]
            transactions.append(transaction)

        te = TransactionEncoder()
        te_ary = te.fit(transactions).transform(transactions)
        df_encoded = pd.DataFrame(te_ary, columns=te.columns_)

        min_support = 0.02

        # ===== APRIORI =====
        start_apriori = time.time()
        apriori_sets = apriori(df_encoded, min_support=min_support, use_colnames=True)
        apriori_rules = association_rules(apriori_sets, metric="lift", min_threshold=1.0)
        apriori_time = round(time.time() - start_apriori, 2)
        apriori_lift = round(apriori_rules['lift'].mean(), 2) if not apriori_rules.empty else 0

        # ===== FP-GROWTH =====
        start_fpgrowth = time.time()
        fp_sets = fpgrowth(df_encoded, min_support=min_support, use_colnames=True)
        fp_rules = association_rules(fp_sets, metric="lift", min_threshold=1.0)
        fp_time = round(time.time() - start_fpgrowth, 2)
        fp_lift = round(fp_rules['lift'].mean(), 2) if not fp_rules.empty else 0

        # ====== Recommendation Logic =======
        recommendation = ""
        if apriori_lift > fp_lift:
            recommendation = "Apriori has higher average lift."
        elif fp_lift > apriori_lift:
            recommendation = "FP-Growth has higher average lift."
        else:
            recommendation = "Both algorithms have similar lift."

        if apriori_time < fp_time:
            recommendation += " Apriori is faster."
        elif fp_time < apriori_time:
            recommendation += " FP-Growth is faster."

        # ===== Save metrics =====
        context['comparison'] = {
            'apriori': {'total_rules': len(apriori_rules), 'avg_lift': apriori_lift, 'exec_time': apriori_time},
            'fp_growth': {'total_rules': len(fp_rules), 'avg_lift': fp_lift, 'exec_time': fp_time},
            'recommendation': recommendation
        }

        # ====== PLOTS ======
        labels = ['Apriori', 'FP-Growth']
        total_rules = [len(apriori_rules), len(fp_rules)]
        avg_lifts = [apriori_lift, fp_lift]
        exec_times = [apriori_time, fp_time]

        # Plot 1 - Total Rules
        plt.figure(figsize=(6, 4))
        plt.bar(labels, total_rules, color=['blue', 'green'])
        plt.title('Total Rules Comparison')
        plt.ylabel('Number of Rules')
        plot1 = f"{uuid.uuid4()}.png"
        plt.tight_layout()
        plt.savefig(os.path.join(settings.MEDIA_ROOT, plot1))
        plt.close()

        # Plot 2 - Average Lift
        plt.figure(figsize=(6, 4))
        plt.bar(labels, avg_lifts, color=['blue', 'green'])
        plt.title('Average Lift Comparison')
        plt.ylabel('Average Lift')
        plot2 = f"{uuid.uuid4()}.png"
        plt.tight_layout()
        plt.savefig(os.path.join(settings.MEDIA_ROOT, plot2))
        plt.close()

        # Plot 3 - Execution Time
        plt.figure(figsize=(6, 4))
        plt.bar(labels, exec_times, color=['blue', 'green'])
        plt.title('Execution Time Comparison')
        plt.ylabel('Time (seconds)')
        plot3 = f"{uuid.uuid4()}.png"
        plt.tight_layout()
        plt.savefig(os.path.join(settings.MEDIA_ROOT, plot3))
        plt.close()

        context['plot1'] = f"/media/{plot1}"
        context['plot2'] = f"/media/{plot2}"
        context['plot3'] = f"/media/{plot3}"

        fs.delete(filename)

    return render(request, 'comparison_analysis.html', context)


def upload_and_run(request):
    context = {}

    if request.method == 'POST':
        dataset = request.FILES.get('dataset')
        algorithm = request.POST.get('algorithm')

        if not dataset or not algorithm:
            context['msg'] = "Please upload a CSV file and select an algorithm."
            return render(request, 'upload_and_run.html', context)

        # Save uploaded CSV temporarily
        fs = FileSystemStorage()
        filename = fs.save(dataset.name, dataset)
        file_path = fs.path(filename)

        try:
            df = pd.read_csv(file_path)
        except Exception as e:
            context['msg'] = f"Error reading CSV: {e}"
            return render(request, 'upload_and_run.html', context)

        df.fillna(0, inplace=True)
        df = df.applymap(str)

        # Convert to transactions
        transactions = []
        for _, row in df.iterrows():
            transaction = [str(item) for item in row if item not in ['0', 'nan', '']]
            transactions.append(transaction)

        te = TransactionEncoder()
        te_ary = te.fit(transactions).transform(transactions)
        df_encoded = pd.DataFrame(te_ary, columns=te.columns_)

        # ✅ Track execution time
        start_time = time.time()

        min_support = 0.02
        if algorithm == 'apriori':
            frequent_itemsets = apriori(df_encoded, min_support=min_support, use_colnames=True)
        else:
            frequent_itemsets = fpgrowth(df_encoded, min_support=min_support, use_colnames=True)

        rules = association_rules(frequent_itemsets, metric="lift", min_threshold=1.0)
        exec_time = round(time.time() - start_time, 2)

        if rules.empty:
            context['msg'] = "No rules found."
        else:
            context['rules'] = rules[['antecedents', 'consequents', 'support', 'confidence', 'lift']].to_html(classes="table table-striped", index=False)
            context['metrics'] = {
                'total_rules': len(rules),
                'avg_lift': round(rules['lift'].mean(), 2),
                'exec_time': exec_time  # ✅ this will now show in the template!
            }

            # === Create Plot ===
            plt.figure(figsize=(10,6))
            scatter = plt.scatter(rules['support'], rules['confidence'], s=rules['lift']*100, c=rules['lift'], cmap='viridis', alpha=0.6, edgecolors="w", linewidth=0.5)
            plt.colorbar(scatter)
            plt.xlabel('Support')
            plt.ylabel('Confidence')
            plt.title(f'{algorithm.capitalize()} Algorithm - Rules Visualization')
            plt.tight_layout()

            plot_filename = f"{uuid.uuid4()}.png"
            plot_path = os.path.join(settings.MEDIA_ROOT, plot_filename)
            plt.savefig(plot_path)
            plt.close()

            context['plot_url'] = f"/media/{plot_filename}"
            request.session['plot_url'] = context['plot_url']  # make it available globally

        fs.delete(filename)

    return render(request, 'upload_and_run.html', context)

def visualize_insights(request):
    plot_url = request.session.get('plot_url', None)
    return render(request, 'visualize_insights.html', {'plot_url': plot_url})


def about(request):
    return render(request,"about.html")

def index(request):
    return render(request,"index.html")

def login(request):
    msg = ""
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")

        try:
            # Query to check email and password
            cursor.execute("SELECT * FROM user_registration_details WHERE email=%s AND password=%s", (email, password))
            user = cursor.fetchone()
            if user:
                # Store session details
                request.session['user_id'] = user[0]
                request.session['user_name'] = user[1]
                return redirect('userdashboard')
            else:
                msg = "Invalid email or password!"
        except Exception as e:
            msg = "Error: " + str(e)

    return render(request, "login.html", {"msg": msg})

def register(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        password = request.POST.get("password")
        reg_date = datetime.now().date()
        reg_time = datetime.now().time()

        try:
            cursor.execute(
                "INSERT INTO user_registration_details (name, email, password, registration_date, registration_time) VALUES (%s, %s, %s, %s, %s)",
                (name, email, password, reg_date, reg_time)
            )
            arm_insight_db.commit()
            messages.success(request, "Registration successful! Please login.")
            return redirect('login')
        except pymysql.IntegrityError:
            messages.error(request, "Email or password already exists!")
        except Exception as e:
            messages.error(request, "Error: " + str(e))

    return render(request, "register.html")

def team(request):
    return render(request,"team.html")

def userdashboard(request):
    return render(request,"userdashboard.html")

# Run ARM Algorithms
def run_arm(request):
    msg = ""
    rules_html = ""

    # Ensure dataset exists
    dataset_path = request.session.get('dataset_path')
    if not dataset_path or not os.path.exists(dataset_path):
        msg = "Please upload a dataset first!"
        return render(request, "run_arm.html", {"msg": msg})

    if request.method == "POST":
        algorithm = request.POST.get("algorithm")

        # Load uploaded dataset
        df = pd.read_csv(dataset_path)

        # Preprocess
        if 'itemDescription' in df.columns and 'Member_number' in df.columns and 'Date' in df.columns:
            transactions = df.groupby(['Member_number', 'Date'])['itemDescription'].apply(list).values.tolist()
        else:
            transactions = df.apply(lambda row: row.dropna().tolist(), axis=1).tolist()

        # Encode
        te = TransactionEncoder()
        te_ary = te.fit(transactions).transform(transactions)
        df_encoded = pd.DataFrame(te_ary, columns=te.columns_)

        # Auto thresholds based on dataset size
        num_tx = len(transactions)
        if num_tx < 500:
            min_support = 0.01
            min_confidence = 0.2
        elif num_tx < 2000:
            min_support = 0.02
            min_confidence = 0.3
        else:
            min_support = 0.05
            min_confidence = 0.4

        # Run algorithm
        if algorithm == 'apriori':
            frequent_itemsets = apriori(df_encoded, min_support=min_support, use_colnames=True)
        elif algorithm == 'fp_growth':
            frequent_itemsets = fpgrowth(df_encoded, min_support=min_support, use_colnames=True)
        else:
            msg = "Invalid algorithm selected"
            return render(request, "run_arm.html", {"msg": msg})

        # Generate rules
        if frequent_itemsets.empty:
            msg = f"No frequent itemsets found (min_support = {min_support})."
        else:
            rules = association_rules(frequent_itemsets, metric="confidence", min_threshold=min_confidence)
            if rules.empty:
                msg = f"No rules found (min_confidence = {min_confidence})."
            else:
                rules = rules[['antecedents', 'consequents', 'support', 'confidence', 'lift']]
                rules['antecedents'] = rules['antecedents'].apply(lambda x: ', '.join(list(x)))
                rules['consequents'] = rules['consequents'].apply(lambda x: ', '.join(list(x)))
                rules_html = rules.head(10).to_html(classes="table table-bordered table-striped", index=False)
                msg = "Rules generated successfully!"

    return render(request, "run_arm.html", {"msg": msg, "rules_html": rules_html})
    

def logout(request):
    return render(request,"index.html")

