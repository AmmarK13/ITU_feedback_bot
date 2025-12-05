from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

opt = Options()
opt.add_experimental_option("debuggerAddress", "localhost:8989")

service = Service(r"C:\Users\user\chromedriver-win64\chromedriver.exe")
driver = webdriver.Chrome(service=service, options=opt)

driver.get("https://cms.itu.edu.pk/")
print("CMS loaded with your session.")
