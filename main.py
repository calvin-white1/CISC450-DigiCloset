import closets
import users



#users.create_user("testuser", "password123", "fake@email.com")

print(users.get_user_id("testuser"))  # pass the username of the user you want to retrieve the ID for

print(users.get_user_id("testuser"))  # pass the username of the user you want to retrieve the ID for

print(users.get_user(1000008))  # pass the user ID of the user you want to retrieve the details for

print(users.verify_login("testuser", "password123"))  # pass the username and password of the user you want to verify the login for

print(users.email_exists("fake@email.com"))  # pass the email of the user you want to check if it exists

print(users.create_user("testuser", "password123", "fake@email.com"))