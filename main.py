import closets
import users
import clothing


#users.create_user("userName", "Password1!", "america@stinks.web")
#closets.add_Closet("closet1", users.get_user_id("userName"))
#print(closets.get_closets(users.get_user_id("userName")))
#closets.remove_Closet(10000010)
clothing.addClothing("clothing_type", "color", 10000013 )

#users.create_user("deanson", "Password1!", "dean@stinks.web")
#closets.add_Closet("closetDEan", users.get_user_id("deanson"))
print(closets.get_closets(users.get_user_id("deanson")))