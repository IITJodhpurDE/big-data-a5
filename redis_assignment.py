import csv
import re
from traceback import print_stack
from pyparsing import Regex
import redis
# Redis search imports are not needed for basic operations
# https://redis.readthedocs.io/en/stable/examples.html
import sys

class Redis_Client():
    redis = None
    
    def __init__(self):
        self.redis = None
    
    """
    Connect to redis with "host", "port", "db", "username" and "password".
    """
    def connect(self):
        try:
            # Connect to localhost Redis without authentication
            self.redis = redis.Redis(
                host='localhost',
                port=6379,
                db=0,
                decode_responses=True
            )
            # Test connection
            self.redis.ping()
            print("Connect to Redis successfully.")
        except Exception as e:
            print(f"Error connecting to Redis: {e}")
            print_stack()
    
    """
    Load the users dataset into Redis DB.
    """
    def load_users(self, file):
        result = 0
        try:
            with open(file, 'r') as f:
                for line in f:
                    # Parse the line - format: "user:1" "first_name" "Mohammed" ...
                    parts = line.strip().split('"')
                    # Filter out empty strings and whitespace
                    parts = [p.strip() for p in parts if p.strip()]
                    
                    if len(parts) >= 2:
                        # First part is the key (e.g., "user:1")
                        key = parts[0]
                        
                        # Remaining parts are field-value pairs
                        user_data = {}
                        for i in range(1, len(parts), 2):
                            if i + 1 < len(parts):
                                field_name = parts[i]
                                field_value = parts[i + 1]
                                user_data[field_name] = field_value
                        
                        # Store as Redis Hash
                        self.redis.hset(key, mapping=user_data)
                        result += 1
            
            print(f"Load data for user: {result} users loaded")
        except Exception as e:
            print(f"Error loading users: {e}")
            print_stack()
        
        return result
    
    """
    Load the scores dataset into Redis DB.
    """
    def load_scores(self):  # leaderboards for users
        pipe = self.redis.pipeline()
        result = []
        
        try:
            # Open and read from file
            with open('userscores.csv', 'r') as f:
                csv_reader = csv.DictReader(f)
                for row in csv_reader:
                    user_id = row['user:id']
                    score = float(row['score'])
                    leaderboard = row['leaderboard']
                    
                    # Add to sorted set for each leaderboard
                    leaderboard_key = f"leaderboard:{leaderboard}"
                    pipe.zadd(leaderboard_key, {user_id: score})
            
            result = pipe.execute()
            print(f"Load data for scores: {len(result)} entries loaded")
        except Exception as e:
            print(f"Error loading scores: {e}")
            print_stack()
        
        return result
    
    """
    Delete all users in the DB.
    """
    def delete_users(self, hashes):
        pipe = self.redis.pipeline()
        for hash in hashes:
            pipe.delete(hash)
        
        result = pipe.execute()
        return result
    
    """
    Erase everything in the DB.
    """
    def delete_all(self):
        self.redis.flushdb()
    
    """
    Return all the attribute of the user by usr
    """
    def query1(self, usr):
        print("Executing query 1.")
        try:
            key = f"user:{usr}"
            result = self.redis.hgetall(key)
            print(f"User {usr} attributes:")
            print(result)
            return result
        except Exception as e:
            print(f"Error in query1: {e}")
            return None
    
    """
    Return the coordinate (longitude and latitude) of the user by the usr.
    """
    def query2(self, usr):
        print("Executing query 2.")
        try:
            key = f"user:{usr}"
            longitude = self.redis.hget(key, 'longitude')
            latitude = self.redis.hget(key, 'latitude')
            coordinates = {'longitude': longitude, 'latitude': latitude}
            print(f"User {usr} coordinates:")
            print(coordinates)
            return coordinates
        except Exception as e:
            print(f"Error in query2: {e}")
            return None
    
    """
    Get the keys and last names of the users whose ids do not start with an odd number.
    We want to search for a subset of keyspace with the cursor at 1280.
    To avoid the searching of the entire keyspace, we only want to go through only a small number of
    elements per call.
    That is, we expect to only search through the subset of the keyspace, and then incrementally iterate the
    next keyspace only if needed.
    (https://redis.io/commands/scan/). You can test the scan query in the redis-cli.
    """
    def query3(self):
        print("Executing query 3.")
        print("Get the keys and last names of the users whose ids do not start with an odd number.")
        print("Searching for the keyspace start at cursor 1280.")
        
        try:
            userids = []
            result_lastnames = []
            
            # Start scanning from cursor 1280
            cursor = 1280
            
            # Scan with pattern matching for user keys
            cursor, keys = self.redis.scan(cursor=cursor, match='user:*', count=100)
            
            for key in keys:
                # Extract the user id from the key (e.g., "user:1" -> "1")
                user_id = key.split(':')[1]
                
                # Check if the id does not start with an odd number (starts with even: 0,2,4,6,8)
                if user_id[0] in ['0', '2', '4', '6', '8']:
                    userids.append(key)
                    last_name = self.redis.hget(key, 'last_name')
                    result_lastnames.append(last_name)
            
            print(f"User IDs (not starting with odd): {userids}")
            print(f"Last names: {result_lastnames}")
            return userids, result_lastnames
        except Exception as e:
            print(f"Error in query3: {e}")
            return None, None
    
    """
    Return the female in China or Russia with the latitude between 40 and 46.
    """
    def query4(self):
        print("Executing query 4.")
        
        try:
            # Manual search since RediSearch may not be available
            # Get all user keys
            result = []
            cursor = 0
            count = 0
            
            while True:
                cursor, keys = self.redis.scan(cursor=cursor, match='user:*', count=100)
                
                for key in keys:
                    gender = self.redis.hget(key, 'gender')
                    country = self.redis.hget(key, 'country')
                    latitude_str = self.redis.hget(key, 'latitude')
                    
                    if latitude_str:
                        latitude = float(latitude_str)
                        
                        # Check conditions: female AND (China OR Russia) AND latitude between 40 and 46
                        if (gender == 'female' and 
                            (country == 'China' or country == 'Russia') and 
                            40 <= latitude <= 46):
                            
                            user_data = self.redis.hgetall(key)
                            result.append({key: user_data})
                            count += 1
                
                if cursor == 0:
                    break
            
            print(f"Found {count} female users in China or Russia with latitude between 40 and 46:")
            for item in result:
                for key, data in item.items():
                    print(f"{key}: {data}")
            
            return result
        except Exception as e:
            print(f"Error in query4: {e}")
            print_stack()
            return None
    
    """
    Get the email ids of the top 10 players(in terms of score) in leaderboard:2
    """
    def query5(self):
        print("Executing query 5.")
        
        try:
            # Get top 10 from leaderboard:2 (highest scores first)
            leaderboard_key = "leaderboard:2"
            
            # ZREVRANGE returns members in descending order of score
            top_users = self.redis.zrevrange(leaderboard_key, 0, 9, withscores=True)
            
            result = []
            print(f"Top 10 players in leaderboard:2:")
            for user_key, score in top_users:
                email = self.redis.hget(user_key, 'email')
                result.append(email)
                print(f"{user_key}: {email} (score: {score})")
            
            print(f"\nEmail IDs: {result}")
            return result
        except Exception as e:
            print(f"Error in query5: {e}")
            return None


# Main execution
if __name__ == "__main__":
    rs = Redis_Client()
    rs.connect()
    
    # Load data
    rs.load_users("users.txt")
    rs.load_scores()
    
    print("\n" + "="*80 + "\n")
    
    # Execute queries
    rs.query1(299)
    print("\n" + "="*80 + "\n")
    
    rs.query2(2836)
    print("\n" + "="*80 + "\n")
    
    rs.query3()
    print("\n" + "="*80 + "\n")
    
    rs.query4()
    print("\n" + "="*80 + "\n")
    
    rs.query5()
