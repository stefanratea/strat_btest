#@title Process functions
import numpy
##### Calculate log return for vector
def log_return(arr1):
    var = (numpy.log(arr1) - numpy.log(numpy.roll(arr1, 1))) * 100
    #var[0] = 0
    var = var[1:]
    var = var.reset_index(drop=True)
    return var

def log_returnold(arr1):
    var = (numpy.log(arr1) - numpy.log(numpy.roll(arr1, 1))) * 100
    var[0] = 0
    return var

#print(log_return([ 1, 2, 3, 4]))
#plot_bar([1,2,3],[2,3,4])