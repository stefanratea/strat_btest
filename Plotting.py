#@title Plot
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
##### Plotting
def plot_basic(arr_x, arr_y):
  fig, ax = plt.subplots(figsize =(8, 4),
                         tight_layout = True)

  year_month_formatter = mdates.DateFormatter('%H:%M:%S')
  ax.xaxis.set_major_formatter(year_month_formatter) # formatter for major axis only

  ax.plot(arr_x, arr_y)
  plt.show()
  return

def plot_hist(arr):
  fig, axs = plt.subplots(figsize =(8, 4),
                          tight_layout = True)
  axs.hist(arr, bins = 100)
  plt.show()
  return

def plot_bar(arr_x, arr_y):
  fig, axs = plt.subplots(figsize =(8, 4),
                          tight_layout = True)

  axs.step(arr_x, arr_y)
  plt.show()
  return

def visualize_loss(history, title):
    loss = history.history["loss"]
    val_loss = history.history["val_loss"]
    epochs = range(len(loss))
    plt.figure()
    plt.plot(epochs, loss, "b", label="Training loss")
    plt.plot(epochs, val_loss, "r", label="Validation loss")
    plt.title(title)
    plt.xlabel("Epochs")
    plt.ylabel("Loss")
    plt.legend()
    plt.show()

def show_heatmap(data):
    plt.matshow(data.corr())
    plt.xticks(range(data.shape[1]), data.columns, fontsize=14, rotation=90)
    plt.gca().xaxis.tick_bottom()
    plt.yticks(range(data.shape[1]), data.columns, fontsize=14)
    cb = plt.colorbar()
    cb.ax.tick_params(labelsize=14)
    plt.title("Feature Correlation Heatmap", fontsize=14)
    plt.show()

def show_plot(plot_data, delta, title):
    labels = ["History", "True Future", "Past Prediction", "Future Prediction"]
    marker = [".-", "rx", "go", ">"]
    time_steps = list(range(-(plot_data[0].shape[0]), 0))
    if delta:
        future = delta
    else:
        future = 0

    plt.title(title)
    for i, val in enumerate(plot_data):
        if i:
            if i == len(labels)-1:
                plt.plot(1, plot_data[i], marker[i], markersize=5, label=labels[i])
            else:
                plt.plot(future, plot_data[i], marker[i], markersize=5, label=labels[i])
        else:
            plt.plot(time_steps, plot_data[i].flatten(), marker[i], label=labels[i])
    plt.legend()
    plt.xlim([time_steps[0], (future + 1) * 2])
    plt.xlabel("Time-Step")
    plt.show()
    return

def show_plot_v2(plot_data, delta, title):
    fig, ax = plt.subplots(figsize =(8, 4))

    labels = ["History", "True Future", "Past Prediction", "Future Prediction"]
    marker = [".-", "rx", "go", ">"]
    time_steps = list(range(-(plot_data[0].shape[0]), 0))
    if delta:
        future = delta
    else:
        future = 0

    plt.title(title)
    for i, val in enumerate(plot_data):
        if i:
            if i == len(labels)-1:
                ax.plot(1, plot_data[i], marker[i], markersize=5, label=labels[i])
                ax.annotate(str(round(plot_data[i])), xy=(1, plot_data[i]), size=7)
            else:
                ax.plot(future, plot_data[i], marker[i], markersize=5, label=labels[i])
                ax.annotate(str(round(plot_data[i])), xy=(future, plot_data[i]), size=7)
        else:
            ax.plot(time_steps, plot_data[i].flatten(), marker[i], label=labels[i])
    plt.legend()
    plt.xlim([time_steps[0], (future + 1) * 2])
    plt.xlabel("Time-Step")
    plt.xticks(time_steps)
    plt.show()
    return

def show_plot_Persistent(plot_data, delta, title):
    labels = ["History", "True Future", "Model Prediction"]
    marker = [".-", "rx", "go"]
    time_steps = list(range(-(plot_data[0].shape[0]), 0))
    if delta:
        future = delta
    else:
        future = 0

    plt.title(title)
    for i, val in enumerate(plot_data):
        if i:
            plt.plot(future, plot_data[i], marker[i], markersize=10, label=labels[i])
        else:
            plt.plot(time_steps, plot_data[i].flatten(), marker[i], label=labels[i])
    plt.legend()
    plt.xlim([time_steps[0], (future + 1) * 2])
    plt.xlabel("Time-Step")
    #plt.ion()
    #fig, ax = plt.subplots()
    #plt.show()
    return #pltToImg(fig)

# def displayPersistentValue(value):
#     return HTML("""
#       <span>{value}</span>
#   """.format(value=value))

def plot_depth(bid_df, ask_df):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize =(12, 4))

    bid_df = bid_df.iloc[::-1]
    ax1.step(bid_df['price'], bid_df['quantity'], color='green')
    plt.setp(ax1.get_xticklabels(), rotation=70, horizontalalignment='right', size=6)
    plt.setp(ax1.get_yticklabels(), rotation=30, horizontalalignment='right')
    fig.suptitle('BID / ASK')
    ax2.step(ask_df['price'], ask_df['quantity'], color='red')
    plt.setp(ax2.get_xticklabels(), rotation=70, horizontalalignment='right', size=6)
    plt.setp(ax2.get_yticklabels(), rotation=30, horizontalalignment='right')
    plt.show()