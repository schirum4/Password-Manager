#Importing required Libraries
import sqlite3, hashlib
import base64
from tkinter import *
from tkinter import simpledialog
from functools import partial
from random import randint
import uuid
import os
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
from cryptography.fernet import Fernet
import pyperclip
import re
from base64 import b64decode
from cryptography import fernet

# Here, I took random salt value to avoid attacks and default backend provided by cryptography.
backend = default_backend()
salt = b'2444'

#I am using PBKDF2-HMAC algorithm, hash function as SHA256 for key derivation.
kdf = PBKDF2HMAC(
    algorithm=hashes.SHA256(),
    length=32,
    salt=salt,
    iterations=100000,
    backend=backend
)



encryptionKey = fernet.Fernet.generate_key()

#creating encrypt and decrypt functions, using fernet with the derived key.

def encrypt(message: bytes, key: bytes) -> bytes:
    return Fernet(key).encrypt(message)

def decrypt(message: bytes, token: bytes) -> bytes:
    return Fernet(token).decrypt(message)


#creating database, here I used sqlite

with sqlite3.connect('chirumamilla.db') as db:
    cursor = db.cursor()

#Creating table name called masterpassword to store user's master passwords only in encryption form.

cursor.execute("""
CREATE TABLE IF NOT EXISTS masterpassword(
id INTEGER PRIMARY KEY,
password TEXT NOT NULL,
recoveryKey TEXT NOT NULL);
""")

#Creating table name called vault to store user's requried website passwords only in encryption form.

cursor.execute("""
CREATE TABLE IF NOT EXISTS vault(
id INTEGER PRIMARY KEY,
website TEXT NOT NULL,
username TEXT NOT NULL,
password TEXT NOT NULL);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS user(
id INTEGER PRIMARY KEY,
username TEXT NOT NULL,
password TEXT NOT NULL);
""")



#Creating PopUp window

def popUp(text):
    try:
        answer = simpledialog.askstring("input string", text)
        return answer
    except Exception as e:
        print(f"Error in popUp: {e}")  # Debug statement
        return None  # Return None in case of error

#Initiating window and title as Password Manager

window = Tk()
window.update()

window.title("Password Manager")

#Creating hashPassword function to encrypt passwords

def hashPassword(input):
    hash1 = hashlib.sha256(input)
    hash1 = hash1.hexdigest()

    return hash1

# Function to check password strength
def check_password_strength(password):
    # Regular expressions to check various criteria
    has_digit = re.search(r"\d", password)
    has_lower = re.search(r"[a-z]", password)
    has_upper = re.search(r"[A-Z]", password)
    has_special = re.search(r"[!@#$%^&*()-+=]", password)

    # Calculate strength based on criteria met
    strength = 0
    if len(password) >= 8:
        strength += 1
    if has_digit:
        strength += 1
    if has_lower:
        strength += 1
    if has_upper:
        strength += 1
    if has_special:
        strength += 1

    return strength


def firstTimeScreen():
    cursor.execute('DELETE FROM vault')
        
    for widget in window.winfo_children():
        widget.destroy()
        
    #creating text entries and buttons with various sizes and colors.

    window.geometry('600x250')
    lbl = Label(window, text="Choose a Master Password")
    lbl.config(anchor=CENTER)
    lbl.pack(pady=5)

    txt = Entry(window, width=20, show="*", bg='white', fg='black')
    txt.pack()
    txt.focus()

    lbl1 = Label(window, text="Confrim Master password")
    lbl1.config(anchor=CENTER)
    lbl1.pack(pady=5)

    txt1 = Entry(window, width=20, show="", bg='white', fg='black')
    txt1.pack()
    
    strength_label = Label(window, text="")
    strength_label.pack()
    
    # Function to update password strength label
    def update_strength():
        password = txt.get()
        strength = check_password_strength(password)
        strength_label.config(text=f"Password Strength: {strength}/5")
        
    # Binding entry widget to update password strength label
    txt.bind("<KeyRelease>", lambda event: update_strength())
    
    
   # This function returns StrongPassword to user.
    def StrongPassword():
        txt.delete(0, END)
        txt1.delete(0, END)
        
        len = 10
        password = ''

        for i in range(len):
            
            password+=chr(randint(33, 126))
        txt.insert(0,password)
        txt1.insert(0,password)
    # This code is to create button.    
    btn = Button(window, text="Generate Strong Password", command=StrongPassword, bg='#90EE90', fg='black' )
    btn.pack(pady=10)

    # The Functin savePassword is to encrypt the password using the above hash function and store it in database. 
    def savePassword():
        if txt.get() == txt1.get():
            sql = "DELETE FROM masterpassword WHERE id = 1"

            cursor.execute(sql)

            hashedPassword = hashPassword(txt.get().encode('utf-8'))
            key = str(uuid.uuid4().hex)
            recoveryKey = hashPassword(key.encode('utf-8'))
            
            insert_password = """INSERT INTO masterpassword(password, recoveryKey)
            VALUES(?, ?) """
            cursor.execute(insert_password, ((hashedPassword), (recoveryKey)))
            db.commit()

            recoveryScreen(key)
        # If password doesn't it will pop out this message.
        else:
            lbl.config(text="Passwords doesnot match", fg='red')
    

    btn = Button(window, text="Save Master Password", command=savePassword, bg='#90EE90', fg='black' )
    btn.pack(pady=10)
    
    def createUser():
        # Get username and password from the user
        username = popUp("Enter Username")
        password = popUp("Enter Password")

        # Hash the password before storing it in the database
        hashedPassword = hashPassword(password.encode('utf-8'))

        # Store the username and hashed password in the database
        insert_user = """INSERT INTO user(username, password)
        VALUES(?, ?) """
        cursor.execute(insert_user, ((username), (hashedPassword)))
        db.commit()

        # Proceed to login screen
        userLoginScreen()

    btn = Button(window, text="Create User", command=createUser, bg='#90EE90', fg='black' )
    btn.pack(pady=10)
    
#This recoveryScreen function will popup recoverykey, with that key user's can reset password.    

def recoveryScreen(key):
    for widget in window.winfo_children():
        widget.destroy()

    window.geometry('600x200')
    lbl = Label(window, text="Save this key to be able to recover account")
    lbl.config(anchor=CENTER)
    lbl.pack(pady=5)

    lbl1 = Label(window, text=key)
    lbl1.config(anchor=CENTER)
    lbl1.pack(pady=5)
    # User's should copy this key to re-set Password.
    def copyKey():
        pyperclip.copy(lbl1.cget("text"))

    btn = Button(window, text="Copy Key", command=copyKey, bg='#90EE90', fg='black')
    btn.pack(pady=10)

    def done():
        vaultScreen()
    #Again button creating.
    btn = Button(window, text="Done", command=done, bg='#90EE90', fg='black')
    btn.pack(pady=5)
    
def userLoginScreen():
    for widget in window.winfo_children():
        widget.destroy()

    window.geometry('600x250')

    lbl = Label(window, text="Enter Username")
    lbl.config(anchor=CENTER)
    lbl.pack(pady=10)

    username_entry = Entry(window, width=20, bg='white', fg='black')
    username_entry.pack()
    username_entry.focus()

    lbl1 = Label(window, text="Enter Password")
    lbl1.config(anchor=CENTER)
    lbl1.pack(pady=10)

    password_entry = Entry(window, width=20, show="*", bg='white', fg='black')
    password_entry.pack()

    lbl2 = Label(window)
    lbl2.config(anchor=CENTER)
    lbl2.pack()

    def checkUserPassword():
        username = username_entry.get()
        password = hashPassword(password_entry.get().encode('utf-8'))

        cursor.execute('SELECT * FROM user WHERE username = ? AND password = ?', [(username), (password)])
        user = cursor.fetchall()

        if user:
            # User logged in successfully, show the vault screen
            vaultScreen()
        else:
            username_entry.delete(0, 'end')
            password_entry.delete(0, 'end')
            lbl2.config(text="Invalid Username or Password", fg='red')

    btn = Button(window, text="Login", command=checkUserPassword, bg='#90EE90', fg='black')
    btn.pack(pady=3)
    

    
#Function resetScreen will re-set password with recovery key.
def resetScreen():
    for widget in window.winfo_children():
        widget.destroy()
    #This window will ask for recovery key.
    window.geometry('600x250')
    lbl = Label(window, text="Enter Recovery Key")
    lbl.config(anchor=CENTER)
    lbl.pack(pady=10)

    txt = Entry(window, width=20, bg='white', fg='black')
    txt.pack()
    txt.focus()

    lbl1 = Label(window)
    lbl1.config(anchor=CENTER)
    lbl1.pack()
    #Fetching recoverykey from database.
    def getRecoveryKey():
        recoveryKeyCheck = hashPassword(str(txt.get()).encode('utf-8'))
        cursor.execute('SELECT * FROM masterpassword WHERE id = 1 AND recoveryKey = ?', [(recoveryKeyCheck)])
        return cursor.fetchall()
    #Comparing recoverkey with recoverykey in database.
    def checkRecoveryKey():
        checked = getRecoveryKey()

        if checked:
            firstTimeScreen()
        #If not matches this message will popup.
        else:
            txt.delete(0, 'end')
            lbl1.config(text='Wrong Key',fg='red')
    #button to check key
    btn = Button(window, text="Check Key", command=checkRecoveryKey, bg='#90EE90', fg='black')
    btn.pack(pady=45)

# Create a signup screen function
def signupScreen():
    for widget in window.winfo_children():
        widget.destroy()

    window.geometry('600x250')

    lbl = Label(window, text="Enter Username")
    lbl.config(anchor=CENTER)
    lbl.pack(pady=10)

    username_entry = Entry(window, width=20, bg='white', fg='black')
    username_entry.pack()
    username_entry.focus()

    lbl1 = Label(window, text="Enter Password")
    lbl1.config(anchor=CENTER)
    lbl1.pack(pady=10)

    password_entry = Entry(window, width=20, show="*", bg='white', fg='black')
    password_entry.pack()

    lbl2 = Label(window)
    lbl2.config(anchor=CENTER)
    lbl2.pack()
    
    strength_label1 = Label(window, text="")
    strength_label1.pack()
    
    # Function to update password strength label
    def update_strength():
        password = password_entry.get()
        strength = check_password_strength(password)
        strength_label1.config(text=f"Password Strength: {strength}/5")
        
    # Binding entry widget to update password strength label
    password_entry.bind("<KeyRelease>", lambda event: update_strength())

    def createUser():
        username = username_entry.get()
        password = hashPassword(password_entry.get().encode('utf-8'))

        insert_user = """INSERT INTO user(username, password)
        VALUES(?, ?) """
        cursor.execute(insert_user, (username, password))
        db.commit()

        # Proceed to login screen
        userLoginScreen()

    btn = Button(window, text="Create Account", command=createUser, bg='#90EE90', fg='black')
    btn.pack(pady=3)

#Now, login screen creation.
def loginScreen():
    for widget in window.winfo_children():
        widget.destroy()

    window.geometry('600x250')

    lbl = Label(window, text="Enter  Master Password")
    lbl.config(anchor=CENTER)
    lbl.pack(pady=10)

    txt = Entry(window, width=20, show="*", bg='white', fg='black')
    txt.pack()
    txt.focus()

    lbl1 = Label(window)
    lbl1.config(anchor=CENTER)
    lbl1.pack(side=TOP)
    #fetching password from the database.
    def getMasterPassword():
        checkHashedPassword = hashPassword(txt.get().encode('utf-8'))
        cursor.execute('SELECT * FROM masterpassword WHERE id = 1 AND password = ?', [(checkHashedPassword)])
        return cursor.fetchall()
    #comparing both passwords.
    def checkPassword():
        password = getMasterPassword()

        if password:
            vaultScreen()
        #If not match this message will popup.
        else:
            txt.delete(0, 'end')
            lbl1.config(text="Wrong Password", fg='red')
    #User can re-set password.
    def resetPassword():
        resetScreen()
    #buttons for submit and reset password.
    btn = Button(window, text="Submit", command=checkPassword, bg='#90EE90', fg='black')
    btn.pack(pady=3)

    btn = Button(window, text="Reset Password", command=resetPassword, bg='#90EE90', fg='black')
    btn.pack(pady=5)

    def loginAsUser():
        userLoginScreen()

    btn = Button(window, text="Login as User", command=loginAsUser, bg='#90EE90', fg='black')
    btn.pack(pady=3)

    def goToSignup():
        signupScreen()

    btn = Button(window, text="Sign Up", command=goToSignup, bg='#90EE90', fg='black')
    btn.pack(pady=3)

#The function vaultscreen will gives users to add passwords and username for particular website.
def vaultScreen():
    for widget in window.winfo_children():
        widget.destroy()

    def addEntry():
        try:
            text1 = "Website"
            text2 = "Username"
            text3 = "Password"
            
            # Prompting user input and checking for None before proceeding
            website_input = popUp(text1)
            if website_input is None:
                print("No website input provided; returning.")  # Debug statement
                return  # Exit the function if no input is provided
            
            website = encrypt(website_input.encode(), encryptionKey)
            
            username_input = popUp(text2)
            if username_input is None:
                print("No username input provided; returning.")  # Debug statement
                return  # Exit the function if no input is provided
            
            username = encrypt(username_input.encode(), encryptionKey)
            
            password_input = popUp(text3)
            if password_input is None:
                print("No password input provided; returning.")  # Debug statement
                return  # Exit the function if no input is provided
            
            password = encrypt(password_input.encode(), encryptionKey)
            
            # Inserting encrypted data into the database
            insert_fields = "INSERT INTO vault(website, username, password) VALUES (?, ?, ?)"
            cursor.execute(insert_fields, (website, username, password))
            db.commit()
            
            print("Entry added successfully.")  # Debug statement
            vaultScreen()  # Refresh the vault screen to show the new entry
        except Exception as e:
            print(f"Error in addEntry: {e}")  # Debug statement
            # Additional error handling or fallback logic here

    #If user want to delete the entry, user can do and the function removeEntry will update in the database.
    def removeEntry(input):
        cursor.execute("DELETE FROM vault WHERE id = ?", (input,))
        db.commit()
        vaultScreen()
        

    #creating window screen for passwords storage for user.
    window.geometry('750x550')
    window.resizable(height=None, width=None)
    lbl = Label(window, text="Password Manager", font=("Arial", 20))
    lbl.grid(column=1)
    lbl.config(anchor=CENTER)
    
    #Button to add new entry.
    btn = Button(window, text="Add a New Entry", command=addEntry, bg='#90EE90', fg='black')
    btn.grid(column=1, pady=10)
    
    # Button for Logout
    btn_logout = Button(window, text="Logout", command=logout, bg='#90EE90', fg='black')
    btn_logout.grid(column=2, row=0, padx=10, pady=10)


    # Here, I used grid to create columns for website,username,password.
    lbl = Label(window, text="Website")
    lbl.grid(row=2, column=0, padx=80)
    lbl = Label(window, text="Username")
    lbl.grid(row=2, column=1, padx=80)
    lbl = Label(window, text="Password")
    lbl.grid(row=2, column=2, padx=80)
    #To Retrive data.
    cursor.execute('SELECT * FROM vault')
    if (cursor.fetchall() != None):
        i = 0
        while True:
            cursor.execute('SELECT * FROM vault')
            array = cursor.fetchall()

            if (len(array) == 0):
                break
            #Here, Decrypting the data from database and displaying in password manager window.
            lbl1 = Label(window, text=(decrypt(array[i][1], encryptionKey)), font=("Arial", 12))
            lbl1.grid(column=0, row=(i+3))
            lbl2 = Label(window, text=(decrypt(array[i][2], encryptionKey)), font=("Arial", 12))
            lbl2.grid(column=1, row=(i+3))
            lbl3 = Label(window, text=(decrypt(array[i][3], encryptionKey)), font=("Arial", 12))
            lbl3.grid(column=2, row=(i+3))
            # Creating button to delete entries.
            btn = Button(window, text="Delete", command=  partial(removeEntry, array[i][0]), bg='#90EE90', fg='black')
            btn.grid(column=3, row=(i+3), pady=10)

            i = i +1

            cursor.execute('SELECT * FROM vault')
            if (len(cursor.fetchall()) <= i):
                break
            
# Added logout functionality
def logout():
    for widget in window.winfo_children():
        widget.destroy()
    loginScreen()

cursor.execute('SELECT * FROM masterpassword')
if not cursor.fetchone():  # If no master password, go to setup
    firstTimeScreen()
else:
            # Check if there are any users to determine next screen
    cursor.execute('SELECT * FROM user')
    if cursor.fetchall():
        loginScreen()  # Show login if users exist
    else:
        signupScreen()  # Show signup if no users exist
window.mainloop()
