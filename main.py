import closets
import users
import clothing
clothing.add_clothing(2,3,4)
print(clothing.get_all())
rows = closets.get_closets(1000000)   # pass the logged-in user's ID
for row in rows:
    print(row)
    



print(closets.get_closets(1000000))  # pass the logged-in user's ID


