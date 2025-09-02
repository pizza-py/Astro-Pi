'''
Imports and initiations:
'''
from exif import Image #For extracting the longitude and latitude from pictures
from time import sleep,time #sleep() function to pause execution, and time() function to primarily find the difference in time between two lines of code
from picamera import PiCamera #To take pictures
import math #For math functions
from orbit import ISS

timestart = time() #This is the time at the very start of the program
iss = ISS()
camera = PiCamera()
camera.resolution = (1920,1080)
speeds = [] #This is the list into which we save our values for speed

#-----------------------------------------------------------------------------------------------
'''
Functions:
'''
def convert(angle):
    """
    Convert a `skyfield` Angle to an EXIF-appropriate
    representation (rationals)
    e.g. 98° 34' 58.7 to "98/1,34/1,587/10"

    Return a tuple containing a boolean and the converted angle,
    with the boolean indicating if the angle is negative.
    """
    sign, degrees, minutes, seconds = angle.signed_dms()
    exif_angle = f'{degrees:.0f}/1,{minutes:.0f}/1,{seconds*10:.0f}/10'
    return sign < 0, exif_angle

def custom_capture(image):
    """Use `camera` to capture an `image` file with lat/long EXIF data."""
    location = iss.coordinates()

    # Convert the latitude and longitude to EXIF-appropriate representations
    south, exif_latitude = convert(location.latitude)
    west, exif_longitude = convert(location.longitude)

    # Set the EXIF tags specifying the current location
    camera.exif_tags['GPS.GPSLatitude'] = exif_latitude
    camera.exif_tags['GPS.GPSLatitudeRef'] = "S" if south else "N"
    camera.exif_tags['GPS.GPSLongitude'] = exif_longitude
    camera.exif_tags['GPS.GPSLongitudeRef'] = "W" if west else "E"

    # Capture the image
    camera.capture(image, "jpeg", True)

#The Haversine function is a convenient little formula that we can use to calculate the distance between two locations on a sphere using their longitude and latitude
def haversine(latitude1, longitude1, latitude2, longitude2):
    #Difference between latitudes and longitudes in radians
    dLat = (latitude2 - latitude1) * math.pi / 180.0 
    dLon = (longitude2 - longitude1) * math.pi / 180.0 
 
    #Converting latitidues to radians
    latitude1 = (latitude1) * math.pi / 180.0 
    latitude2 = (latitude2) * math.pi / 180.0
    
    #Application of formula:
    a = (pow(math.sin(dLat / 2), 2) + 
         pow(math.sin(dLon / 2), 2) * 
             math.cos(latitude1) * math.cos(latitude2)); 
    rad = 6783 #6783 is the radius of the ISS's orbit in km
    c = 2 * math.asin(math.sqrt(a)) 
    return rad * c

#Before we can apply the formula, we first need to format the latitude and longitude from [Degrees,Minutes,Seconds] as purely Degrees
#Like hours, there are 60 minutes in one degree, and 3600 seconds in one degree.

def convertToDecimalDegrees(x):
    degrees = x[0]
    minutes = x[1]
    seconds = x[2]
    return degrees + (minutes/60) + (seconds/3600)

#-----------------------------------------------------------------------------------
'''
Main loop:
'''

#Main idea: We take a picture and call it pic1. We wait a bit and then take pic2 - these are both saved to files thanks to the capture() function
#Find the change in time (dtime) between the two pictures using time() markers.
#Then we open the files, extract the longitude and latitude using exif, convert these to decimal degrees, then plug them into the haversine formula to find the distance
#Finally, speed = distance/time, and we append this value to the speeds list to be evaluated later
#We repeat this process by taking a pic 3 then comparing pic 2 and 3, then taking a pic 4 and comparing 3 and 4 etc.


custom_capture("pic1.jpg") #We used the video port to obtain images faster, and therefore decrease error
time1 = time()
for i in range(41): #In total this loop will run 41 times, taking 41 pictures: the last picture is taken outside the loop for a grand total of 42 pictures (maximum)
    pic1FileName = f"pic{i+1}.jpg" #On the 0th iteration, str(i+1) will be 1 and str(i+2) will be 2. On the 1st iteration, str(i+1) will be 2 and str(i+2) will be 3 etc.
    pic2FileName = f"pic{i+2}.jpg"
    sleep(5)
    custom_capture(pic2FileName)
    time2 = time()
    dtime = time2-time1 #Difference in time between two pictures
    dtime -= 0.25 #This is an estimation of the read/write speed of the hardware - obtained this value through experimentation on astro pi computers on earth
    with open(pic1FileName,"rb") as data1, open(pic2FileName,"rb") as data2:
        pic1,pic2 = Image(data1),Image(data2) #Opens both pictures and converts them to exif format
        
        #Converting their latitudes and longitudes to decimal degrees
        try:
            lat1 = convertToDecimalDegrees(pic1.gps_latitude)
            lat2 = convertToDecimalDegrees(pic2.gps_latitude)
            long1 = convertToDecimalDegrees(pic1.gps_longitude)
            long2 = convertToDecimalDegrees(pic2.gps_longitude)
            
            distance = haversine(lat1,long1,lat2,long2) #Haversine formula calculates distance
            speeds.append(distance/dtime) #Finds speed and appends it to speeds list
        except AttributeError:
            continue #This is just in case, for whatever reason, the code is unable to find a longitude and latitude for a specific picture
        
    time1 = time2 
    if (time()-timestart) > 540: #If the time elapsed since the start of execution is greater than 540 (9 minutes), we break the loop so as to not exceed the 10 minute limit
        break

camera.close()

'''
Data processing:
'''

#Finding the average speed to 5 decimal places using the mean
total=0
for i in range(len(speeds)):
    total += speeds[i]
avgSpeed = round(total/len(speeds),5)

timeEnd = time() #This is (roughly) the time at the very end of the program
totalTime = timeEnd - timestart #Therefore this is the total time elapsed
totalMinutes = int(totalTime // 60)
totalRemainingSeconds = int(totalTime % 60)

with open("result.txt","a") as file:
    file.write("***RESULTS***\n\n\n")
    file.write(f"Average speed calculated: {avgSpeed}km/s\n\n")
    file.write(f"List of speeds: {speeds}\n\n")
    file.write(f"Total time elapsed: {totalTime}s ({totalMinutes} minutes {totalRemainingSeconds} seconds)\n")
    file.write(f"Total pictures taken: {len(speeds)+1}/42")
    
