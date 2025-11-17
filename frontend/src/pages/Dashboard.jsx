import React, { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  UserGroupIcon,
  VideoCameraIcon,
  CheckCircleIcon,
  ExclamationTriangleIcon,
} from '@heroicons/react/24/outline';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { format } from 'date-fns';

// API functions
import { getDashboardStats, getTodayAttendance, getLiveFeeds, getRecentAlerts } from '../api';

function Dashboard() {
  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: getDashboardStats,
  });

  const { data: attendance, isLoading: attendanceLoading } = useQuery({
    queryKey: ['today-attendance'],
    queryFn: getTodayAttendance,
    refetchInterval: 30000, // Refresh every 30 seconds
  });

  const { data: alerts } = useQuery({
    queryKey: ['recent-alerts'],
    queryFn: getRecentAlerts,
    refetchInterval: 10000, // Refresh every 10 seconds
  });

  // Stats cards data
  const statsCards = [
    {
      name: 'Total Users',
      value: stats?.totalUsers || 0,
      icon: UserGroupIcon,
      change: '+12%',
      changeType: 'increase',
    },
    {
      name: 'Active Cameras',
      value: stats?.activeCameras || 0,
      icon: VideoCameraIcon,
      change: `${stats?.totalCameras || 0} total`,
      changeType: 'neutral',
    },
    {
      name: "Today's Attendance",
      value: stats?.todayAttendance || 0,
      icon: CheckCircleIcon,
      change: `${stats?.attendanceRate || 0}%`,
      changeType: stats?.attendanceRate > 90 ? 'increase' : 'decrease',
    },
    {
      name: 'Active Alerts',
      value: stats?.activeAlerts || 0,
      icon: ExclamationTriangleIcon,
      change: stats?.criticalAlerts ? `${stats.criticalAlerts} critical` : 'No critical',
      changeType: stats?.criticalAlerts > 0 ? 'decrease' : 'neutral',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div>
        <h1 className="text-2xl font-semibold text-gray-900">Dashboard</h1>
        <p className="mt-1 text-sm text-gray-500">
          Welcome back! Here's what's happening with your attendance system today.
        </p>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {statsCards.map((item) => (
          <div
            key={item.name}
            className="relative bg-white pt-5 px-4 pb-12 sm:pt-6 sm:px-6 shadow rounded-lg overflow-hidden"
          >
            <dt>
              <div className="absolute bg-indigo-500 rounded-md p-3">
                <item.icon className="h-6 w-6 text-white" aria-hidden="true" />
              </div>
              <p className="ml-16 text-sm font-medium text-gray-500 truncate">{item.name}</p>
            </dt>
            <dd className="ml-16 pb-6 flex items-baseline sm:pb-7">
              <p className="text-2xl font-semibold text-gray-900">{item.value}</p>
              <p
                className={`ml-2 flex items-baseline text-sm font-semibold ${
                  item.changeType === 'increase'
                    ? 'text-green-600'
                    : item.changeType === 'decrease'
                    ? 'text-red-600'
                    : 'text-gray-500'
                }`}
              >
                {item.change}
              </p>
            </dd>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Attendance trend */}
        <div className="bg-white shadow rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Attendance Trend (Last 7 Days)</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={stats?.attendanceTrend || []}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="present" stroke="#10b981" name="Present" />
              <Line type="monotone" dataKey="absent" stroke="#ef4444" name="Absent" />
              <Line type="monotone" dataKey="late" stroke="#f59e0b" name="Late" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Department breakdown */}
        <div className="bg-white shadow rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Department Attendance</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={stats?.departmentStats || []}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="department" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="present" fill="#10b981" name="Present" />
              <Bar dataKey="absent" fill="#ef4444" name="Absent" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent attendance & alerts */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Recent attendance */}
        <div className="bg-white shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Recent Check-ins</h3>
            <div className="flow-root">
              <ul className="-my-5 divide-y divide-gray-200">
                {attendance?.recent?.slice(0, 5).map((record) => (
                  <li key={record.id} className="py-4">
                    <div className="flex items-center space-x-4">
                      <div className="flex-shrink-0">
                        <img
                          className="h-10 w-10 rounded-full"
                          src={record.userImage || '/default-avatar.png'}
                          alt={record.userName}
                        />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-gray-900 truncate">{record.userName}</p>
                        <p className="text-sm text-gray-500 truncate">{record.department}</p>
                      </div>
                      <div className="flex-shrink-0 text-right">
                        <p className="text-sm text-gray-900">{format(new Date(record.timestamp), 'HH:mm')}</p>
                        <p
                          className={`text-xs ${
                            record.status === 'present'
                              ? 'text-green-600'
                              : record.status === 'late'
                              ? 'text-yellow-600'
                              : 'text-red-600'
                          }`}
                        >
                          {record.status}
                        </p>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>

        {/* Recent alerts */}
        <div className="bg-white shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Recent Alerts</h3>
            <div className="flow-root">
              <ul className="-my-5 divide-y divide-gray-200">
                {alerts?.slice(0, 5).map((alert) => (
                  <li key={alert.id} className="py-4">
                    <div className="flex items-start space-x-3">
                      <ExclamationTriangleIcon
                        className={`h-6 w-6 ${
                          alert.severity === 'critical'
                            ? 'text-red-600'
                            : alert.severity === 'high'
                            ? 'text-orange-500'
                            : 'text-yellow-500'
                        }`}
                      />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-gray-900">{alert.title}</p>
                        <p className="text-sm text-gray-500">{alert.message}</p>
                        <p className="text-xs text-gray-400 mt-1">
                          {format(new Date(alert.createdAt), 'MMM dd, HH:mm')}
                        </p>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>

      {/* Live camera feeds preview */}
      <div className="bg-white shadow rounded-lg p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Live Camera Feeds</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {stats?.cameras?.slice(0, 4).map((camera) => (
            <div key={camera.id} className="relative aspect-video bg-gray-900 rounded-lg overflow-hidden">
              <div className="absolute top-2 left-2 bg-black bg-opacity-50 text-white text-xs px-2 py-1 rounded">
                {camera.name}
              </div>
              <div
                className={`absolute top-2 right-2 h-2 w-2 rounded-full ${
                  camera.isOnline ? 'bg-green-500' : 'bg-red-500'
                }`}
              />
              {/* In production, display actual video stream */}
              <div className="flex items-center justify-center h-full text-white text-sm">
                Live Feed
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default Dashboard;
