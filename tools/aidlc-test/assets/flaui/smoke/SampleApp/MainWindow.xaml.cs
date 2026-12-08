using System.Collections.Generic;
using System.Windows;

namespace SampleApp;

public partial class MainWindow : Window
{
    readonly Dictionary<string, string> orders = new() { ["O1"] = "UNPAID", ["O2"] = "PAID" };

    public MainWindow() => InitializeComponent();

    void OpenOrder_Click(object sender, RoutedEventArgs e) =>
        OrderStatus.Text = orders.TryGetValue(OrderId.Text, out var s) ? s : "NOT FOUND";

    void CancelOrder_Click(object sender, RoutedEventArgs e)
    {
        if (!orders.TryGetValue(OrderId.Text, out var s)) return;
        if (s == "UNPAID") { orders[OrderId.Text] = "CANCELLED"; OrderStatus.Text = "CANCELLED"; Message.Text = ""; }
        else Message.Text = "Order already paid";
    }
}
