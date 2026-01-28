import React, { useState } from 'react';
import {
  View,
  Text,
  TextInput,
  StyleSheet,
  TouchableOpacity,
  ScrollView,
  KeyboardAvoidingView,
  Platform,
  Alert,
  ActivityIndicator,
} from 'react-native';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import axios from 'axios';
import Constants from 'expo-constants';
import { useAuth } from '../../lib/auth';

const API_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

export default function CreateOrderScreen() {
  const router = useRouter();
  const { user, token } = useAuth();
  const [loading, setLoading] = useState(false);
  const [step, setStep] = useState(1); // 1: Pickup, 2: Dropoff, 3: Package, 4: Review

  const [orderData, setOrderData] = useState({
    pickup: {
      address: '',
      lat: 9.0820, // Mock Lagos coordinates
      lng: 8.6753,
      contact_name: user?.full_name || '',
      contact_phone: user?.phone || '',
      instructions: '',
    },
    dropoff: {
      address: '',
      lat: 9.0570,
      lng: 7.4898,
      contact_name: '',
      contact_phone: '',
      instructions: '',
    },
    package: {
      description: '',
      weight: null,
      fragile: false,
      value: null,
    },
  });

  const [quote, setQuote] = useState<any>(null);

  const handleGetQuote = async () => {
    setLoading(true);
    try {
      const response = await axios.post(
        `${API_URL}/api/orders/quote`,
        {},
        {
          params: {
            pickup_lat: orderData.pickup.lat,
            pickup_lng: orderData.pickup.lng,
            dropoff_lat: orderData.dropoff.lat,
            dropoff_lng: orderData.dropoff.lng,
          },
          headers: { Authorization: `Bearer ${token}` },
        }
      );
      setQuote(response.data);
      setStep(4);
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to get quote');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateOrder = async () => {
    setLoading(true);
    try {
      const response = await axios.post(
        `${API_URL}/api/orders/`,
        {
          customer_id: user?.id,
          pickup: orderData.pickup,
          dropoff: orderData.dropoff,
          package: orderData.package,
        },
        { headers: { Authorization: `Bearer ${token}` } }
      );

      Alert.alert('Success', 'Order created successfully!', [
        {
          text: 'View Order',
          onPress: () => router.push(`/customer/orders/${response.data.id}`),
        },
      ]);
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to create order');
    } finally {
      setLoading(false);
    }
  };

  const renderPickupStep = () => (
    <View>
      <Text style={styles.stepTitle}>Pickup Location</Text>
      
      <View style={styles.inputContainer}>
        <Text style={styles.label}>Pickup Address *</Text>
        <TextInput
          style={styles.input}
          placeholder="Enter pickup address"
          value={orderData.pickup.address}
          onChangeText={(text) =>
            setOrderData({ ...orderData, pickup: { ...orderData.pickup, address: text } })
          }
          multiline
        />
      </View>

      <View style={styles.inputContainer}>
        <Text style={styles.label}>Contact Name</Text>
        <TextInput
          style={styles.input}
          placeholder="Contact person name"
          value={orderData.pickup.contact_name}
          onChangeText={(text) =>
            setOrderData({ ...orderData, pickup: { ...orderData.pickup, contact_name: text } })
          }
        />
      </View>

      <View style={styles.inputContainer}>
        <Text style={styles.label}>Contact Phone</Text>
        <TextInput
          style={styles.input}
          placeholder="Phone number"
          value={orderData.pickup.contact_phone}
          onChangeText={(text) =>
            setOrderData({ ...orderData, pickup: { ...orderData.pickup, contact_phone: text } })
          }
          keyboardType="phone-pad"
        />
      </View>

      <View style={styles.inputContainer}>
        <Text style={styles.label}>Special Instructions</Text>
        <TextInput
          style={[styles.input, styles.textArea]}
          placeholder="Any special instructions for pickup"
          value={orderData.pickup.instructions}
          onChangeText={(text) =>
            setOrderData({ ...orderData, pickup: { ...orderData.pickup, instructions: text } })
          }
          multiline
          numberOfLines={3}
        />
      </View>

      <TouchableOpacity
        style={styles.nextButton}
        onPress={() => setStep(2)}
        disabled={!orderData.pickup.address}
      >
        <Text style={styles.nextButtonText}>Next: Dropoff Location</Text>
      </TouchableOpacity>
    </View>
  );

  const renderDropoffStep = () => (
    <View>
      <Text style={styles.stepTitle}>Dropoff Location</Text>
      
      <View style={styles.inputContainer}>
        <Text style={styles.label}>Dropoff Address *</Text>
        <TextInput
          style={styles.input}
          placeholder="Enter dropoff address"
          value={orderData.dropoff.address}
          onChangeText={(text) =>
            setOrderData({ ...orderData, dropoff: { ...orderData.dropoff, address: text } })
          }
          multiline
        />
      </View>

      <View style={styles.inputContainer}>
        <Text style={styles.label}>Contact Name *</Text>
        <TextInput
          style={styles.input}
          placeholder="Recipient name"
          value={orderData.dropoff.contact_name}
          onChangeText={(text) =>
            setOrderData({ ...orderData, dropoff: { ...orderData.dropoff, contact_name: text } })
          }
        />
      </View>

      <View style={styles.inputContainer}>
        <Text style={styles.label}>Contact Phone *</Text>
        <TextInput
          style={styles.input}
          placeholder="Recipient phone"
          value={orderData.dropoff.contact_phone}
          onChangeText={(text) =>
            setOrderData({ ...orderData, dropoff: { ...orderData.dropoff, contact_phone: text } })
          }
          keyboardType="phone-pad"
        />
      </View>

      <View style={styles.inputContainer}>
        <Text style={styles.label}>Delivery Instructions</Text>
        <TextInput
          style={[styles.input, styles.textArea]}
          placeholder="Any special instructions for delivery"
          value={orderData.dropoff.instructions}
          onChangeText={(text) =>
            setOrderData({ ...orderData, dropoff: { ...orderData.dropoff, instructions: text } })
          }
          multiline
          numberOfLines={3}
        />
      </View>

      <View style={styles.buttonRow}>
        <TouchableOpacity style={styles.backButton} onPress={() => setStep(1)}>
          <Text style={styles.backButtonText}>Back</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.nextButton}
          onPress={() => setStep(3)}
          disabled={!orderData.dropoff.address || !orderData.dropoff.contact_name}
        >
          <Text style={styles.nextButtonText}>Next: Package Details</Text>
        </TouchableOpacity>
      </View>
    </View>
  );

  const renderPackageStep = () => (
    <View>
      <Text style={styles.stepTitle}>Package Details</Text>
      
      <View style={styles.inputContainer}>
        <Text style={styles.label}>Package Description *</Text>
        <TextInput
          style={[styles.input, styles.textArea]}
          placeholder="What are you sending?"
          value={orderData.package.description}
          onChangeText={(text) =>
            setOrderData({ ...orderData, package: { ...orderData.package, description: text } })
          }
          multiline
          numberOfLines={3}
        />
      </View>

      <View style={styles.inputContainer}>
        <Text style={styles.label}>Weight (kg)</Text>
        <TextInput
          style={styles.input}
          placeholder="Approximate weight"
          value={orderData.package.weight?.toString() || ''}
          onChangeText={(text) =>
            setOrderData({
              ...orderData,
              package: { ...orderData.package, weight: text ? parseFloat(text) : null },
            })
          }
          keyboardType="decimal-pad"
        />
      </View>

      <View style={styles.inputContainer}>
        <Text style={styles.label}>Estimated Value (₦)</Text>
        <TextInput
          style={styles.input}
          placeholder="Package value"
          value={orderData.package.value?.toString() || ''}
          onChangeText={(text) =>
            setOrderData({
              ...orderData,
              package: { ...orderData.package, value: text ? parseFloat(text) : null },
            })
          }
          keyboardType="decimal-pad"
        />
      </View>

      <TouchableOpacity
        style={styles.checkboxContainer}
        onPress={() =>
          setOrderData({
            ...orderData,
            package: { ...orderData.package, fragile: !orderData.package.fragile },
          })
        }
      >
        <View style={[styles.checkbox, orderData.package.fragile && styles.checkboxChecked]}>
          {orderData.package.fragile && <Ionicons name="checkmark" size={16} color="#FFFFFF" />}
        </View>
        <Text style={styles.checkboxLabel}>This package is fragile</Text>
      </TouchableOpacity>

      <View style={styles.buttonRow}>
        <TouchableOpacity style={styles.backButton} onPress={() => setStep(2)}>
          <Text style={styles.backButtonText}>Back</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.nextButton}
          onPress={handleGetQuote}
          disabled={!orderData.package.description || loading}
        >
          {loading ? (
            <ActivityIndicator color="#FFFFFF" />
          ) : (
            <Text style={styles.nextButtonText}>Get Quote</Text>
          )}
        </TouchableOpacity>
      </View>
    </View>
  );

  const renderReviewStep = () => (
    <View>
      <Text style={styles.stepTitle}>Review & Confirm</Text>
      
      <View style={styles.summaryCard}>
        <View style={styles.summaryRow}>
          <Ionicons name="location" size={20} color="#10B981" />
          <View style={styles.summaryText}>
            <Text style={styles.summaryLabel}>Pickup</Text>
            <Text style={styles.summaryValue}>{orderData.pickup.address}</Text>
          </View>
        </View>

        <View style={styles.summaryRow}>
          <Ionicons name="location" size={20} color="#EF4444" />
          <View style={styles.summaryText}>
            <Text style={styles.summaryLabel}>Dropoff</Text>
            <Text style={styles.summaryValue}>{orderData.dropoff.address}</Text>
          </View>
        </View>

        <View style={styles.summaryRow}>
          <Ionicons name="cube" size={20} color="#4F46E5" />
          <View style={styles.summaryText}>
            <Text style={styles.summaryLabel}>Package</Text>
            <Text style={styles.summaryValue}>{orderData.package.description}</Text>
          </View>
        </View>
      </View>

      {quote && (
        <View style={styles.priceCard}>
          <Text style={styles.priceTitle}>Price Breakdown</Text>
          
          <View style={styles.priceRow}>
            <Text style={styles.priceLabel}>Base Price</Text>
            <Text style={styles.priceValue}>₦{quote.base_price}</Text>
          </View>

          <View style={styles.priceRow}>
            <Text style={styles.priceLabel}>Distance ({quote.distance}km)</Text>
            <Text style={styles.priceValue}>₦{quote.distance_charge}</Text>
          </View>

          {quote.surge_multiplier > 1 && (
            <View style={styles.priceRow}>
              <Text style={[styles.priceLabel, styles.surgeText]}>Surge ({quote.surge_multiplier}x)</Text>
              <Text style={[styles.priceValue, styles.surgeText]}>Peak hours</Text>
            </View>
          )}

          <View style={styles.priceDivider} />

          <View style={styles.priceRow}>
            <Text style={styles.totalLabel}>Total</Text>
            <Text style={styles.totalValue}>₦{quote.total_price}</Text>
          </View>

          <View style={styles.estimateRow}>
            <Ionicons name="time-outline" size={16} color="#6B7280" />
            <Text style={styles.estimateText}>
              Estimated delivery: {quote.estimated_time} mins
            </Text>
          </View>
        </View>
      )}

      <View style={styles.buttonRow}>
        <TouchableOpacity style={styles.backButton} onPress={() => setStep(3)}>
          <Text style={styles.backButtonText}>Back</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.confirmButton}
          onPress={handleCreateOrder}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#FFFFFF" />
          ) : (
            <Text style={styles.confirmButtonText}>Confirm Order</Text>
          )}
        </TouchableOpacity>
      </View>
    </View>
  );

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      style={styles.container}
    >
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backIconButton}>
          <Ionicons name="arrow-back" size={24} color="#111827" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Create Order</Text>
        <View style={styles.placeholder} />
      </View>

      <View style={styles.progressBar}>
        {[1, 2, 3, 4].map((s) => (
          <View
            key={s}
            style={[styles.progressStep, s <= step && styles.progressStepActive]}
          />
        ))}
      </View>

      <ScrollView
        style={styles.content}
        contentContainerStyle={styles.scrollContent}
        keyboardShouldPersistTaps="handled"
      >
        {step === 1 && renderPickupStep()}
        {step === 2 && renderDropoffStep()}
        {step === 3 && renderPackageStep()}
        {step === 4 && renderReviewStep()}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F9FAFB',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: 60,
    paddingHorizontal: 24,
    paddingBottom: 16,
    backgroundColor: '#FFFFFF',
  },
  backIconButton: {
    width: 40,
    height: 40,
    justifyContent: 'center',
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#111827',
  },
  placeholder: {
    width: 40,
  },
  progressBar: {
    flexDirection: 'row',
    paddingHorizontal: 24,
    paddingVertical: 16,
    backgroundColor: '#FFFFFF',
    borderBottomWidth: 1,
    borderBottomColor: '#E5E7EB',
  },
  progressStep: {
    flex: 1,
    height: 4,
    backgroundColor: '#E5E7EB',
    marginHorizontal: 4,
    borderRadius: 2,
  },
  progressStepActive: {
    backgroundColor: '#4F46E5',
  },
  content: {
    flex: 1,
  },
  scrollContent: {
    padding: 24,
  },
  stepTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#111827',
    marginBottom: 24,
  },
  inputContainer: {
    marginBottom: 20,
  },
  label: {
    fontSize: 14,
    fontWeight: '600',
    color: '#374151',
    marginBottom: 8,
  },
  input: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#D1D5DB',
    borderRadius: 12,
    paddingHorizontal: 16,
    paddingVertical: 12,
    fontSize: 16,
    color: '#111827',
  },
  textArea: {
    minHeight: 80,
    textAlignVertical: 'top',
  },
  checkboxContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 24,
  },
  checkbox: {
    width: 24,
    height: 24,
    borderWidth: 2,
    borderColor: '#D1D5DB',
    borderRadius: 6,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  checkboxChecked: {
    backgroundColor: '#4F46E5',
    borderColor: '#4F46E5',
  },
  checkboxLabel: {
    fontSize: 16,
    color: '#374151',
  },
  buttonRow: {
    flexDirection: 'row',
    marginTop: 24,
  },
  backButton: {
    flex: 1,
    paddingVertical: 16,
    borderRadius: 12,
    borderWidth: 2,
    borderColor: '#D1D5DB',
    alignItems: 'center',
    marginRight: 12,
  },
  backButtonText: {
    color: '#374151',
    fontSize: 16,
    fontWeight: '600',
  },
  nextButton: {
    flex: 2,
    backgroundColor: '#4F46E5',
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  nextButtonText: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: '600',
  },
  confirmButton: {
    flex: 2,
    backgroundColor: '#10B981',
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  confirmButtonText: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: '600',
  },
  summaryCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    padding: 16,
    marginBottom: 16,
  },
  summaryRow: {
    flexDirection: 'row',
    marginBottom: 16,
  },
  summaryText: {
    marginLeft: 12,
    flex: 1,
  },
  summaryLabel: {
    fontSize: 12,
    color: '#6B7280',
    marginBottom: 4,
  },
  summaryValue: {
    fontSize: 14,
    color: '#111827',
    fontWeight: '500',
  },
  priceCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    padding: 20,
    marginBottom: 24,
  },
  priceTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#111827',
    marginBottom: 16,
  },
  priceRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  priceLabel: {
    fontSize: 14,
    color: '#6B7280',
  },
  priceValue: {
    fontSize: 14,
    color: '#111827',
    fontWeight: '500',
  },
  surgeText: {
    color: '#F59E0B',
  },
  priceDivider: {
    height: 1,
    backgroundColor: '#E5E7EB',
    marginVertical: 12,
  },
  totalLabel: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#111827',
  },
  totalValue: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#4F46E5',
  },
  estimateRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: '#E5E7EB',
  },
  estimateText: {
    fontSize: 14,
    color: '#6B7280',
    marginLeft: 8,
  },
});
