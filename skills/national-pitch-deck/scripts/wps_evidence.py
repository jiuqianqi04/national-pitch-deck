"""WPS editable comparison chart, tested with two series in a four-category sheet."""
from wps_stage import rgb
def four_pair_chart(stage,name,rows,box,limit,step,colors=('397CB8','FF9500')):
    """rows[0] names the category and two series, then four rows of (label, n, n).
    This narrow helper uses WPS's initial 5 x 4 data range. Do not pad a smaller experiment.
    """
    if len(rows)!=5 or any(len(row)!=3 for row in rows):
        raise ValueError('这个图版只适用于四组、每组两个数值。其他维度请改版或使用 Stage.table。')
    if any(not 0<=x<=limit for row in rows[1:] for x in row[1:]):raise ValueError('柱值超出纵轴范围')
    ob=stage.sh.AddChart(51,*box);ob.Name=name;chart=ob.Chart
    cd=chart.ChartData;cd.Activate();book=cd.Workbook
    try:
        sheet=book.Worksheets(1)
        sheet.Range('A1:D5').ClearContents()
        sheet.Range('A1:C5').Value=tuple(tuple(row) for row in rows)
        if sheet.Range('C5').Value!=rows[4][2]:raise ValueError('工作簿写入失败')
        chart.SetSourceData("Sheet1!$A$1:$C$5",2)
    finally:
        book.Close(True)
    sc=chart.SeriesCollection()
    if sc.Count==3:sc.Item(3).Delete()
    if sc.Count!=2:raise RuntimeError('请检查图表是否保留了模板中的默认系列')
    for j,c in enumerate(colors,1):
        ser=sc.Item(j)
        ser.Format.Fill.Solid();ser.Format.Fill.ForeColor.RGB=rgb(c)
        ser.Format.Line.Visible=0;ser.ApplyDataLabels(2)
        dt=ser.DataLabels();dt.Position=2;dt.Font.Bold=True;dt.Font.Size=16
        dt.Font.Color=rgb('FFFFFF')
    x=chart.Axes(1);y=chart.Axes(2)
    x.TickLabels.Font.Size=14;x.TickLabels.Font.Color=rgb('E1EBFF')
    y.TickLabels.Font.Color=rgb('97B9DC');y.TickLabels.Font.Size=11
    y.MinimumScale=0;y.MaximumScale=limit;y.MajorUnit=step
    y.HasMajorGridlines=False
    chart.ChartGroups(1).GapWidth=55
    chart.HasLegend=True;chart.Legend.Position=-4160
    chart.Legend.Font.Size=14;chart.Legend.Font.Color=rgb('F8FBFF')
    return ob
