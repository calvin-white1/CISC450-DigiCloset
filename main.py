import closets
import users

rows = closets.get_closets(1000000)   # pass the logged-in user's ID
for row in rows:
    print(row)


print(closets.get_closets(1000000))  # pass the logged-in user's ID


