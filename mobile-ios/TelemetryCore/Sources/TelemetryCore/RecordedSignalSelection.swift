extension MeasurementReplay.SignalHistory {
    /// Inspection selects a stored row in the displayed window, not an interpolated value.
    public func sample(atInspectionIndex index: Double) -> MeasurementReplay.RecordedSignalPoint? {
        guard index.isFinite, index >= 0, index <= Double(samples.count - 1) else { return nil }
        return samples[Int(index.rounded())]
    }
}
